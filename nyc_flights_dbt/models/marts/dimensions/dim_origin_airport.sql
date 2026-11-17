
{{ config(materialized='view') }}

SELECT
    airport_key AS origin_airport_key,
    faa AS origin_faa,
    airport_name AS origin_airport_name,
    latitude AS origin_latitude,
    longitude AS origin_longitude,
    altitude AS origin_altitude,
    tz AS origin_tz,
    dst AS origin_dst,
    tzone AS origin_tzone,
    is_nyc_origin
FROM {{ ref('dim_airport') }}
