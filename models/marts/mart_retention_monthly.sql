-- Monthly retention summary for the team-lead dashboard.
-- Warning-sign rule (see docs/recommendation.md):
--   1 missed payment in a row  -> watch (SMS / reminder)
--   2 missed payments in a row -> call list (new)
--   3+ missed payments in a row -> call list (follow-up, highest risk)

with months as (

    select
        month_start,
        count(*) as clients_on_plan,
        sum(case when consecutive_missed = 1 then 1 else 0 end) as watch_1_missed,
        sum(case when consecutive_missed = 2 then 1 else 0 end) as call_new_2_missed,
        sum(case when consecutive_missed >= 3 then 1 else 0 end) as call_followup_3plus_missed,
        sum(case when consecutive_missed = 2 and drops_out_within_3m then 1 else 0 end)
            as call_new_dropped_within_3m,
        sum(reversals) as reversals
    from {{ ref('fct_client_month') }}
    group by 1

),

dropouts as (

    select
        cast(date_trunc('month', outcome_on) as date) as month_start,
        count(*) as dropouts
    from {{ ref('int_client_plan') }}
    where outcome = 'dropped_out'
    group by 1

)

select
    m.month_start,
    m.clients_on_plan,
    coalesce(d.dropouts, 0) as dropouts,
    m.watch_1_missed,
    m.call_new_2_missed,
    m.call_followup_3plus_missed,
    m.call_new_2_missed + m.call_followup_3plus_missed as call_list_total,
    m.reversals,
    -- the 3-month outcome window is only complete for months at least
    -- 3 months before as_of_date
    {{ add_months('m.month_start', 3) }}
        <= cast(date_trunc('month', date '{{ var("as_of_date") }}') as date)
        as outcome_window_complete,
    m.call_new_dropped_within_3m,
    round(m.call_new_dropped_within_3m / nullif(m.call_new_2_missed, 0), 3)
        as call_new_dropout_rate_3m
from months as m
left join dropouts as d
    on m.month_start = d.month_start
