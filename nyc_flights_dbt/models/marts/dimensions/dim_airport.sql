
WITH used_airports AS (
    SELECT origin AS faa
    FROM {{ ref('stg_flights') }}

    UNION

    SELECT dest AS faa
    FROM {{ ref('stg_flights') }}
),

matched AS (
    SELECT
        a.faa,
        a.airport_name,
        a.latitude,
        a.longitude,
        a.altitude,
        a.tz,
        a.dst,
        a.tzone,

        CASE
            WHEN a.faa IN ('EWR', 'JFK', 'LGA')
                THEN CAST(1 AS BIT)
            ELSE CAST(0 AS BIT)
        END AS is_nyc_origin

    FROM used_airports AS u

    INNER JOIN {{ ref('stg_airports') }} AS a
        ON u.faa = a.faa
),

numbered AS (
    SELECT
        CAST(
            ROW_NUMBER() OVER (ORDER BY faa)
            AS INT
        ) AS airport_key,

        faa,
        airport_name,
        latitude,
        longitude,
        altitude,
        tz,
        dst,
        tzone,
        is_nyc_origin

    FROM matched
),

unknown_row AS (
    SELECT
        CAST(-1 AS INT) AS airport_key,
        CAST('UNK' AS VARCHAR(3)) AS faa,
        CAST('Unknown Airport' AS VARCHAR(150))
            AS airport_name,
        CAST(NULL AS FLOAT) AS latitude,
        CAST(NULL AS FLOAT) AS longitude,
        CAST(NULL AS INT) AS altitude,
        CAST(NULL AS SMALLINT) AS tz,
        CAST(NULL AS VARCHAR(1)) AS dst,
        CAST(NULL AS VARCHAR(100)) AS tzone,
        CAST(0 AS BIT) AS is_nyc_origin
)

SELECT * FROM numbered

UNION ALL

SELECT * FROM unknown_row
