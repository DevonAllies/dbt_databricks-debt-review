select
    client_id,
    lower(trim(event_type)) as event_type,
    {{ parse_date('event_date', ['yyyy-MM-dd']) }} as event_date,
    try_cast(recorded_at as timestamp) as recorded_at
from {{ ref('raw_clients_events') }}