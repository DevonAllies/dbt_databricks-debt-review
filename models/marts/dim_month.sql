select distinct
    cast(date_trunc('month', paid_on) as date) as month_start
from {{ ref('stg_payments') }}
where paid_on <= date ' {{ var("as_of_date") }}'