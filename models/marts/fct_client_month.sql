-- One row per client per month on an accepted plan, from the first
-- due month to the last month before dropout / completion / as_of_date.

with grid as (

    select
        c.client_id,
        m.month_start,
        c.outcome,
        c.outcome_on
    from {{ ref('int_client_plan') }} as c
    join {{ ref('dim_month') }} as m
        on m.month_start between c.first_due_month
                             and c.last_month_on_plan

),

-- Payments made before the first due month (e.g. a debit order on the
-- 1st that runs a day or two early) count towards the first month,
-- otherwise arrears are overstated by one instalment for good.
payments as (

    select
        p.client_id,
        greatest(p.month_start, c.first_due_month) as month_start,
        sum(p.net_paid) as net_paid,
        sum(p.reversals) as reversals
    from {{ ref('int_payments_monthly') }} as p
    join {{ ref('int_client_plan') }} as c
        on p.client_id = c.client_id
    group by 1, 2

),

with_due as (

    select
        g.*,
        v.monthly_instalment as amount_due,
        coalesce(p.net_paid, 0) as net_paid,
        coalesce(p.reversals, 0) as reversals
    from grid as g
    join {{ ref('int_plan_versions') }} as v
        on g.client_id = v.client_id
       and g.month_start >= v.effective_from
       and (v.effective_to is null
            or g.month_start < v.effective_to)
    left join payments as p
        on g.client_id = p.client_id
       and g.month_start = p.month_start

),

running as (

    select
        *,
        row_number() over (
            partition by client_id
            order by month_start
        ) as month_on_plan,
        sum(amount_due) over (
            partition by client_id
            order by month_start
            rows between unbounded preceding
                     and current row
        ) - sum(net_paid) over (
            partition by client_id
            order by month_start
            rows between unbounded preceding
                     and current row
        ) as arrears,
        lag(net_paid) over (
            partition by client_id
            order by month_start
        ) as prev_net_paid,
        lag(amount_due) over (
            partition by client_id
            order by month_start
        ) as prev_amount_due
    from with_due

),

-- A month is missed when less than half the instalment came in,
-- unless the client paid a double instalment the month before
-- (early payment that crossed the month boundary, or paying ahead).
missed as (

    select
        *,
        net_paid < amount_due * 0.5
            and not coalesce(prev_net_paid >= prev_amount_due * 1.5, false)
            as missed
    from running

),

flagged as (

    select
        *,
        sum(case when not missed then 1 else 0 end) over (
            partition by client_id
            order by month_start
            rows between unbounded preceding
                     and current row
        ) as paid_streak_group
    from missed

)

select
    client_id,
    month_start,
    month_on_plan,
    amount_due,
    net_paid,
    reversals,
    net_paid >= amount_due as paid_in_full,
    missed,
    sum(case when missed then 1 else 0 end) over (
        partition by client_id, paid_streak_group
        order by month_start
        rows between unbounded preceding
                 and current row
    ) as consecutive_missed,
    arrears,
    round(arrears / amount_due, 1)
        as instalments_behind,
    outcome,
    outcome_on,
    outcome = 'dropped_out'
      and outcome_on > month_start
      and outcome_on < {{ add_months('month_start', 4) }}
        as drops_out_within_3m
from flagged
