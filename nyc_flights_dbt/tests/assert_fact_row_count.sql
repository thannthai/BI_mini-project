
WITH source_count AS (
    SELECT COUNT(*) AS total_rows
    FROM {{ source('nyc_staging', 'flights') }}
),

fact_count AS (
    SELECT COUNT(*) AS total_rows
    FROM {{ ref('fact_flight') }}
)

SELECT
    s.total_rows AS source_rows,
    f.total_rows AS fact_rows

FROM source_count AS s
CROSS JOIN fact_count AS f

WHERE s.total_rows <> f.total_rows
