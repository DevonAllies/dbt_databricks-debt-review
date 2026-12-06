with source as (
    select *
    from {{ ref('raw_payments') }}
    qualify row_number() over (
        partition by payment_id
        order by loaded_at, source_file
    ) = 1
),

cleaned as (
    select
        payment_id,
        client_id,
        coalesce(
            try_to_date(paid_on, 'yyyy-MM-dd'),
            try_to_date(paid_on, 'dd/MM/yyyy')
        ) as paid_on,
        cast(
            replace(
                replace(
                    replace(trim(amount), 'R', ''),
                ' ', ''),
            ',', '.')
        as decimal(12,2)) as amount,
        trim(payment_method) as payment_method,
        case
            when reversal_of is not null then 'reversal'
            else 'payment'
        end as payment_type,
        reversal_of,
        try_cast(loaded_at as timestamp) as loaded_at,
        source_file
    from source

)
select * from cleaned