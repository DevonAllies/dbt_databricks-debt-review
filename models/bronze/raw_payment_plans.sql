select
    *,
    _metadata.file_name as source_file,
    current_timestamp() as ingested_at
from {{ read_landing('payment_plans.csv') }}