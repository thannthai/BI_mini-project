
WITH source_data AS (
    SELECT
        tailnum,
        manufacture_year,
        age_in_2013,
        type,
        manufacturer,
        model,
        engines,
        seats,
        engine

    FROM {{ ref('stg_planes') }}
),

numbered AS (
    SELECT
        CAST(
            ROW_NUMBER() OVER (ORDER BY tailnum)
            AS INT
        ) AS plane_key,

        tailnum,
        manufacture_year,
        age_in_2013,

        CASE
            WHEN age_in_2013 IS NULL
                THEN NULL
            WHEN age_in_2013 < 5
                THEN 'New'
            WHEN age_in_2013 BETWEEN 5 AND 14
                THEN 'Medium'
            ELSE 'Old'
        END AS age_group,

        type,
        manufacturer,
        model,
        engines,
        seats,
        engine

    FROM source_data
),

unknown_row AS (
    SELECT
        CAST(-1 AS INT) AS plane_key,
        CAST('UNKNOWN' AS VARCHAR(10)) AS tailnum,
        CAST(NULL AS SMALLINT) AS manufacture_year,
        CAST(NULL AS INT) AS age_in_2013,
        CAST(NULL AS VARCHAR(10)) AS age_group,
        CAST(NULL AS VARCHAR(100)) AS type,
        CAST(NULL AS VARCHAR(100)) AS manufacturer,
        CAST(NULL AS VARCHAR(100)) AS model,
        CAST(NULL AS SMALLINT) AS engines,
        CAST(NULL AS SMALLINT) AS seats,
        CAST(NULL AS VARCHAR(100)) AS engine
)

SELECT *
FROM numbered

UNION ALL

SELECT *
FROM unknown_row
