with source as (
    select *
    from {{ ref('raw_clients') }}
    qualify row_number() over (
        partition by client_id
        order by ingested_at desc
    ) = 1
),

cleaned as (
    select
        client_id,
        lower(trim(province)) as province_key,
        lower(trim(employment_status)) as employment_status,
        cast(monthly_income as decimal(12,2)) as monthly_income,
        consultant_id,
        coalesce(
            try_to_date(application_date, 'yyyy-MM-dd'),
            try_to_date(application_date, 'dd/MM/yyyy'),
            try_to_date(application_date, 'yyyy/MM/dd')) as application_date,
        coalesce(
            try_to_date(signed_date, 'yyyy-MM-dd'),
            try_to_date(signed_date, 'dd/MM/yyyy'),
            try_to_date(signed_date, 'yyyy/MM/dd')) as signed_date,
        lower(trim(status)) as status
    from source
)

select
    c.client_id,
    p.province_name as province,
    p.province_code,
    c.employment_status,
    c.monthly_income,
    c.consultant_id,
    c.application_date,
    c.signed_date,
    c.status
from cleaned c
left join {{ ref('provinces') }} as p
    on c.province_key = p.province_key