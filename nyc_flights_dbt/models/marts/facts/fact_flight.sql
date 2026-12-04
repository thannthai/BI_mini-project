{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='flight_key',
    on_schema_change='fail',
    indexes=[{'columns': ['flight_key'], 'unique': true, 'type': 'nonclustered'}]
) }}

{% set batch = monthly_flight_batch() %}

WITH flights AS (
    SELECT *
    FROM {{ ref('stg_flights') }}
    {% if is_incremental() and batch is not none %}
    WHERE flight_date >= CONVERT(DATE, '{{ batch[0] }}', 23)
      AND flight_date < CONVERT(DATE, '{{ batch[1] }}', 23)
    {% endif %}
)

SELECT
    {{ flight_key('f') }} AS flight_key,
    d.date_key,
    h.sched_dep_hour_key,
    a.airline_key,
    origin_airport.airport_key AS origin_airport_key,
    dest_airport.airport_key AS dest_airport_key,
    CASE WHEN f.tailnum IS NULL THEN -1 ELSE p.plane_key END AS plane_key,
    ISNULL(w.weather_key, -1) AS weather_key,
    s.flight_status_key,
    CAST(f.flight AS SMALLINT) AS flight_number,
    CAST(f.sched_dep_time AS SMALLINT) AS sched_dep_time,
    CAST(f.dep_delay AS SMALLINT) AS dep_delay_min,
    CAST(f.arr_delay AS SMALLINT) AS arr_delay_min,
    CAST(f.air_time AS SMALLINT) AS air_time_min,
    CAST(f.distance AS SMALLINT) AS distance_miles
FROM flights AS f
LEFT JOIN {{ ref('dim_date') }} AS d ON f.flight_date = d.full_date
LEFT JOIN {{ ref('dim_time_of_day') }} AS h ON f.hour = h.sched_dep_hour_key
LEFT JOIN {{ ref('dim_airline') }} AS a ON f.carrier = a.carrier
LEFT JOIN {{ ref('dim_origin_airport') }} AS origin_airport ON f.origin = origin_airport.faa
LEFT JOIN {{ ref('dim_dest_airport') }} AS dest_airport ON f.dest = dest_airport.faa
LEFT JOIN {{ ref('dim_plane') }} AS p ON f.tailnum = p.tailnum
LEFT JOIN {{ ref('dim_weather') }} AS w
    ON f.origin = w.origin AND f.time_hour_utc = w.time_hour_utc
LEFT JOIN {{ ref('dim_flight_status') }} AS s ON f.flight_status_key = s.flight_status_key
