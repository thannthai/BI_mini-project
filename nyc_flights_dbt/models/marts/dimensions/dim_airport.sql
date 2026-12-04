{{ config(
    pre_hook="{{ begin_dimension_key_check(['airport_key', 'faa']) }}",
    post_hook="{{ finish_dimension_key_check(['airport_key', 'faa']) }}"
) }}

WITH used_airports AS (
    SELECT origin AS faa FROM {{ ref('stg_flights') }}
    UNION
    SELECT dest AS faa FROM {{ ref('stg_flights') }}
)

SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY u.faa) AS INT) AS airport_key,
    u.faa,
    a.airport_name,
    a.latitude,
    a.longitude,
    a.altitude,
    a.tz,
    a.dst,
    a.tzone,
    CAST(CASE WHEN u.faa IN ('EWR', 'JFK', 'LGA') THEN 1 ELSE 0 END AS BIT) AS is_nyc_origin,
    CAST(CASE WHEN a.faa IS NULL THEN 1 ELSE 0 END AS BIT) AS is_inferred
FROM used_airports AS u
LEFT JOIN {{ ref('stg_airports') }} AS a ON u.faa = a.faa
