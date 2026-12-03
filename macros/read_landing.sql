{% macro read_landing(file_path) %}
read_files(
    '{{ var ("landing_path") }}/{{ file_path }}',
    format => 'csv',
    header => true,
    inferColumnTypes => false
)
{% endmacro %}