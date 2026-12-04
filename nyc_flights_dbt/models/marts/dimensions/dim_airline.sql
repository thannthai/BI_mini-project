{{ config(
    pre_hook="{{ begin_dimension_key_check(['airline_key', 'carrier']) }}",
    post_hook="{{ finish_dimension_key_check(['airline_key', 'carrier']) }}"
) }}

WITH source_data AS (
    SELECT
        carrier,
        airline_name
    FROM {{ ref('stg_airlines') }}
)

SELECT
    CAST(
        ROW_NUMBER() OVER (ORDER BY carrier)
        AS INT
    ) AS airline_key,

    carrier,
    airline_name

FROM source_data
