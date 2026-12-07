select
    plan_id,
    client_id,
    cast(version as int) as plan_version,
    cast(monthly_instalment as decimal(12,2)) as monthly_instalment,
    {{ parse_date('proposed_on', ['yyyy-MM-dd']) }} as proposed_on,
    {{ parse_date('accepted_on', ['yyyy-MM-dd']) }} as accepted_on,
    lower(trim(plan_status)) as plan_status
from {{ ref('raw_payment_plans') }}