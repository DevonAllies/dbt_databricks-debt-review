select client_id, month_start, count(*) as n
from {{ ref('fct_client_month') }}
group by 1, 2
having count(*) > 1
