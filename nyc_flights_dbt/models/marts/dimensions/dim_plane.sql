{{ config(
    pre_hook="{{ begin_dimension_key_check(['plane_key', 'tailnum']) }}",
    post_hook="{{ finish_dimension_key_check(['plane_key', 'tailnum']) }}"
) }}

WITH tailnums AS (
    SELECT tailnum FROM {{ ref('stg_planes') }}
    UNION
    SELECT tailnum FROM {{ ref('stg_flights') }} WHERE tailnum IS NOT NULL
),

numbered AS (
    SELECT
        CAST(ROW_NUMBER() OVER (ORDER BY t.tailnum) AS INT) AS plane_key,
        t.tailnum,
        p.manufacture_year,
        p.age_in_2013,
        CASE
            WHEN p.age_in_2013 IS NULL THEN NULL
            WHEN p.age_in_2013 < 5 THEN 'New'
            WHEN p.age_in_2013 < 15 THEN 'Medium'
            ELSE 'Old'
        END AS age_group,
        p.type,
        p.manufacturer,
        p.model,
        p.engines,
        p.seats,
        p.engine,
        CAST(CASE WHEN p.tailnum IS NULL THEN 1 ELSE 0 END AS BIT) AS is_inferred
    FROM tailnums AS t
    LEFT JOIN {{ ref('stg_planes') }} AS p ON t.tailnum = p.tailnum
)

SELECT *
FROM numbered

UNION ALL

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
    CAST(NULL AS VARCHAR(100)) AS engine,
    CAST(0 AS BIT) AS is_inferred
