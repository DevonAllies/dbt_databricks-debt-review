with versions as (
    select
        client_id,
        plan_version,
        monthly_instalment,
        case
            when plan_version = 1 then date '1900-01-01'
            else proposed_on 
        end as effective_from
    from {{ ref('stg_payment_plans') }}
)

select
    client_id,
    plan_version,
    monthly_instalment,
    effective_from,
    lead(effective_from) over (
        partition by client_id
        order by plan_version
    ) as effective_to
from versions