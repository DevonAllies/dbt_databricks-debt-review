with plans as (
    select
        client_id,
        min(accepted_on) as plan_accepted_on
    from {{ ref('stg_payment_plans') }}
    where plan_version = 1
    group by client_id
),

outcomes as (
    select
        client_id,
        max(case when event_type = 'dropped_out' then event_date end) as dropped_out_on,
        max(case when event_type = 'completed' then event_date end) as completed_on
    from {{ ref('stg_client_events') }}
    group by client_id
)

select
    p.client_id,
    p.plan_accepted_on,
    cast(date_trunc('month', {{ add_months('p.plan_accepted_on', 1) }}) as date) as first_due_month,
    case
        when o.dropped_out_on is not null then 'dropped_out'
        when o.completed_on is not null then 'completed'
        else 'active'
    end as outcome,
    coalesce(o.dropped_out_on, o.completed_on) as outcome_on,
    case
        when o.dropped_out_on is not null then {{ add_months("cast(date_trunc('month', o.dropped_out_on) as date)", -1) }}
        when o.completed_on is not null then cast(date_trunc('month', o.completed_on) as date)
        else cast(date_trunc('month', date '{{ var("as_of_date") }}') as date)
    end as last_month_on_plan 
    from plans as p
    left join outcomes as o
        on p.client_id = o.client_id
