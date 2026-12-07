-- Life table: share of clients who have dropped out by each month on
-- plan. Clients still on plan only count while they are observed, so
-- recent clients do not drag the rate down.

with clients as (

    select
        client_id,
        max(month_on_plan) as last_month_observed,
        max(outcome) as outcome
    from {{ ref('fct_client_month') }}
    group by 1

),

max_month as (

    select max(last_month_observed) + 1 as n
    from clients

),

months as (

    select {{ int_series('n', 'month_on_plan') }}
    from max_month

),

hazard as (

    select
        m.month_on_plan,
        sum(case
                when c.last_month_observed >= m.month_on_plan then 1
                when c.last_month_observed = m.month_on_plan - 1
                     and c.outcome = 'dropped_out' then 1
                else 0
            end) as clients_at_risk,
        sum(case
                when c.last_month_observed = m.month_on_plan - 1
                     and c.outcome = 'dropped_out' then 1
                else 0
            end) as dropouts
    from months as m
    cross join clients as c
    group by 1

)

select
    month_on_plan,
    clients_at_risk,
    dropouts,
    round(1 - exp(sum(ln(1 - dropouts / clients_at_risk)) over (
        order by month_on_plan
        rows between unbounded preceding and current row
    )), 4) as cumulative_dropout_rate
from hazard
where clients_at_risk > 0
