
{{ config(materialized='view') }}

SELECT
    airport_key AS dest_airport_key,
    faa AS dest_faa,
    airport_name AS dest_airport_name,
    latitude AS dest_latitude,
    longitude AS dest_longitude,
    altitude AS dest_altitude,
    tz AS dest_tz,
    dst AS dest_dst,
    tzone AS dest_tzone,
    is_nyc_origin
FROM {{ ref('dim_airport') }}
