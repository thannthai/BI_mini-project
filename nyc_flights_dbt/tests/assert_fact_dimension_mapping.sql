{{ configure_fact_failure_capture('assert_fact_dimension_mapping') }}

-- Kiểm tra khóa thực sự trỏ đúng mã nguồn, kể cả sau khi nạp lại dimension.
SELECT {{ flight_key('f') }} AS source_flight_key, fact.flight_key, f.flight_date
FROM {{ ref('stg_flights') }} AS f
LEFT JOIN {{ ref('fact_flight') }} AS fact ON fact.flight_key = {{ flight_key('f') }}
LEFT JOIN {{ ref('dim_airline') }} AS a ON fact.airline_key = a.airline_key
LEFT JOIN {{ ref('dim_origin_airport') }} AS o ON fact.origin_airport_key = o.airport_key
LEFT JOIN {{ ref('dim_dest_airport') }} AS d ON fact.dest_airport_key = d.airport_key
LEFT JOIN {{ ref('dim_plane') }} AS p ON fact.plane_key = p.plane_key
LEFT JOIN {{ ref('dim_weather') }} AS w ON fact.weather_key = w.weather_key
LEFT JOIN {{ ref('stg_weather') }} AS expected_weather
    ON f.origin = expected_weather.origin AND f.time_hour_utc = expected_weather.time_hour_utc
WHERE fact.flight_key IS NULL
   OR fact.date_key <> YEAR(f.flight_date) * 10000 + MONTH(f.flight_date) * 100 + DAY(f.flight_date)
   OR fact.sched_dep_hour_key <> f.hour
   OR fact.flight_status_key <> f.flight_status_key
   OR a.carrier IS NULL OR a.carrier <> f.carrier
   OR o.faa IS NULL OR o.faa <> f.origin
   OR d.faa IS NULL OR d.faa <> f.dest
   OR (f.tailnum IS NULL AND fact.plane_key <> -1)
   OR (f.tailnum IS NOT NULL AND (p.tailnum IS NULL OR p.tailnum <> f.tailnum OR fact.plane_key = -1))
   OR (expected_weather.origin IS NULL AND fact.weather_key <> -1)
   OR (expected_weather.origin IS NOT NULL AND (
       w.origin IS NULL OR w.origin <> f.origin
       OR w.time_hour_utc IS NULL OR w.time_hour_utc <> f.time_hour_utc
   ))
