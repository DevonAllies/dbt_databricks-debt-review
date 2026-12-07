{#
    Cross-database helpers. Each macro dispatches on the adapter:
      default__  -> Databricks / Spark SQL
      duckdb__   -> DuckDB (local runs: `dbt build`, target `local`)
#}


{# ---------- Bronze: select every column of a landing file as text,
   plus the file it came from and when it was ingested. #}

{% macro select_from_landing(file_path) %}
    {{ return(adapter.dispatch('select_from_landing')(file_path)) }}
{% endmacro %}

{% macro default__select_from_landing(file_path) %}
select
    *,
    _metadata.file_name as source_file,
    current_timestamp as ingested_at
from {{ read_landing(file_path) }}
{% endmacro %}

{% macro duckdb__select_from_landing(file_path) %}
{%- set path = var('local_landing_path') ~ '/' ~ file_path -%}
{%- if path.endswith('/') %}{% set path = path ~ '*.csv' %}{% endif -%}
select
    * exclude (filename),
    parse_filename(filename) as source_file,
    current_timestamp as ingested_at
from read_csv(
    '{{ path }}',
    header = true,
    all_varchar = true,
    union_by_name = true,
    filename = true
)
{% endmacro %}


{# ---------- Parse a text date, trying each Spark-style format in turn
   (e.g. ['yyyy-MM-dd', 'dd/MM/yyyy']). Returns null if none match. #}

{% macro parse_date(expr, formats) %}
    {{ return(adapter.dispatch('parse_date')(expr, formats)) }}
{% endmacro %}

{% macro default__parse_date(expr, formats) %}
coalesce(
    {%- for f in formats %}
    try_to_date({{ expr }}, '{{ f }}'){{ ',' if not loop.last }}
    {%- endfor %}
)
{% endmacro %}

{% macro duckdb__parse_date(expr, formats) %}
coalesce(
    {%- for f in formats %}
    cast(try_strptime({{ expr }}, '{{ f | replace('yyyy', '%Y') | replace('MM', '%m') | replace('dd', '%d') }}') as date){{ ',' if not loop.last }}
    {%- endfor %}
)
{% endmacro %}


{# ---------- Add n months to a date (end-of-month safe). #}

{% macro add_months(date_expr, n) %}
    {{ return(adapter.dispatch('add_months')(date_expr, n)) }}
{% endmacro %}

{% macro default__add_months(date_expr, n) %}
add_months({{ date_expr }}, {{ n }})
{% endmacro %}

{% macro duckdb__add_months(date_expr, n) %}
cast({{ date_expr }} + to_months(cast({{ n }} as integer)) as date)
{% endmacro %}


{# ---------- One row per integer 1..n, as column `col`. Used in FROM. #}

{% macro int_series(n_expr, col) %}
    {{ return(adapter.dispatch('int_series')(n_expr, col)) }}
{% endmacro %}

{% macro default__int_series(n_expr, col) %}
explode(sequence(1, {{ n_expr }})) as {{ col }}
{% endmacro %}

{% macro duckdb__int_series(n_expr, col) %}
unnest(range(1, {{ n_expr }} + 1)) as {{ col }}
{% endmacro %}
