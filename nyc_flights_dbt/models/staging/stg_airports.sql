
SELECT
    faa,
    name AS airport_name,
    lat AS latitude,
    lon AS longitude,
    alt AS altitude,
    tz,
    dst,
    tzone

FROM {{ source('nyc_staging', 'airports') }}
