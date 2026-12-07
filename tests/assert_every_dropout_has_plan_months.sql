-- Every client who dropped out should appear in fct_client_month,
-- otherwise dropouts are being lost from the analysis.
select c.client_id
from {{ ref('int_client_plan') }} as c
left join (select distinct client_id from {{ ref('fct_client_month') }}) as f
    on c.client_id = f.client_id
where c.outcome = 'dropped_out'
  and f.client_id is null
