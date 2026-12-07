select
    client_id,
    cast(date_trunc('month', paid_on) as date) as month_start,
    sum(amount) as net_paid,
    sum(case when payment_type = 'reversal' then 1 else 0 end) as reversals
from {{ ref('stg_payments') }}
group by 1, 2