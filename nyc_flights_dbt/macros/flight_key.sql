{% macro flight_key(f) -%}
    CAST(HASHBYTES('MD5', CAST(CONCAT(
        {{ f }}.year, '|',
        {{ f }}.month, '|',
        {{ f }}.day, '|',
        {{ f }}.carrier, '|',
        {{ f }}.flight, '|',
        {{ f }}.origin, '|',
        {{ f }}.sched_dep_time
    ) AS VARCHAR(200))) AS BINARY(16))
{%- endmacro %}
