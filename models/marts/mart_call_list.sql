-- Clients the retention team should contact this month: those with
-- 2 or more missed payments in a row in the latest month.
-- No personal details (POPIA): look clients up in the CRM by client_id.

with latest as (

    select max(month_start) as month_start
    from {{ ref('fct_client_month') }}

),

last_payment as (

    select
        client_id,
        max(paid_on) as last_payment_on
    from {{ ref('stg_payments') }}
    where payment_type = 'payment'
    group by 1

),

recent_reversals as (

    select
        f.client_id,
        sum(f.reversals) as reversals_last_3m
    from {{ ref('fct_client_month') }} as f
    cross join latest as l
    where f.month_start > {{ add_months('l.month_start', -3) }}
    group by 1

)

select
    f.month_start as list_month,
    f.client_id,
    c.consultant_id,
    case
        when f.consecutive_missed >= 3 then '1. Follow-up: 3+ missed in a row'
        else '2. New: 2 missed in a row'
    end as priority,
    f.consecutive_missed,
    f.month_on_plan,
    f.amount_due,
    f.arrears,
    f.instalments_behind,
    lp.last_payment_on,
    coalesce(r.reversals_last_3m, 0) as reversals_last_3m
from {{ ref('fct_client_month') }} as f
join latest as l
    on f.month_start = l.month_start
left join {{ ref('stg_clients') }} as c
    on f.client_id = c.client_id
left join last_payment as lp
    on f.client_id = lp.client_id
left join recent_reversals as r
    on f.client_id = r.client_id
where f.consecutive_missed >= 2
  and f.outcome = 'active'
