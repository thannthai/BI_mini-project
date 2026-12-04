{{ configure_fact_failure_capture('assert_flight_consistency') }}

SELECT
    f.flight_key,
    TRY_CONVERT(DATE, CONVERT(CHAR(8), f.date_key), 112) AS flight_date,
    f.flight_status_key,
    s.status_code,
    s.is_departed,
    s.has_arrival_data,
    f.dep_delay_min,
    f.arr_delay_min,
    f.air_time_min
FROM {{ ref('fact_flight') }} AS f
LEFT JOIN {{ ref('dim_flight_status') }} AS s ON f.flight_status_key = s.flight_status_key
WHERE s.status_code IS NULL
   OR s.status_code NOT IN ('cancelled', 'departed_no_arrival', 'on_time', 'late')
   OR s.is_departed IS NULL
   OR s.has_arrival_data IS NULL
   OR (s.status_code = 'cancelled' AND (
       s.is_departed <> 0 OR s.has_arrival_data <> 0 OR f.dep_delay_min IS NOT NULL
       OR f.arr_delay_min IS NOT NULL OR f.air_time_min IS NOT NULL
   ))
   OR (s.status_code = 'departed_no_arrival' AND (
       s.is_departed <> 1 OR s.has_arrival_data <> 0 OR f.dep_delay_min IS NULL
       OR f.arr_delay_min IS NOT NULL OR f.air_time_min IS NOT NULL
   ))
   OR (s.status_code IN ('on_time', 'late') AND (
       s.is_departed <> 1 OR s.has_arrival_data <> 1 OR f.arr_delay_min IS NULL
       OR (s.status_code = 'on_time' AND f.arr_delay_min >= 15)
       OR (s.status_code = 'late' AND f.arr_delay_min < 15)
   ))
