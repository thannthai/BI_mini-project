{% macro flight_report_metrics() %}
WITH fact_summary AS (
    SELECT
        COUNT_BIG(*) AS fact_flight,
        COUNT_BIG(*) - COUNT_BIG(DISTINCT f.flight_key) AS duplicate_or_null_flight_keys,
        COUNT_BIG(CASE WHEN p.plane_key = -1 THEN 1 END) AS unknown_plane_flights,
        COUNT_BIG(CASE WHEN p.is_inferred = 1 THEN 1 END) AS inferred_plane_flights,
        COUNT_BIG(CASE WHEN d.is_inferred = 1 THEN 1 END) AS inferred_destination_flights,
        COUNT_BIG(CASE WHEN f.weather_key = -1 THEN 1 END) AS unknown_weather_flights,
        COUNT_BIG(CASE WHEN p.age_group IS NOT NULL THEN 1 END) AS flights_with_plane_age,
        COUNT_BIG(CASE WHEN s.status_code = 'on_time' THEN 1 END) AS on_time,
        COUNT_BIG(CASE WHEN s.status_code = 'late' THEN 1 END) AS late,
        COUNT_BIG(CASE WHEN s.status_code = 'departed_no_arrival' THEN 1 END) AS departed_no_arrival,
        COUNT_BIG(CASE WHEN s.status_code = 'cancelled' THEN 1 END) AS cancelled,
        COUNT_BIG(CASE WHEN s.has_arrival_data = 1 THEN 1 END) AS arrival_count,
        COUNT_BIG(CASE WHEN s.is_departed = 1 THEN 1 END) AS departure_count,
        COUNT_BIG(CASE WHEN s.is_departed = 1 AND f.dep_delay_min >= 15 THEN 1 END) AS late_departures,
        AVG(CAST(f.arr_delay_min AS DECIMAL(10, 2))) AS mean_arr_delay
    FROM {{ ref('fact_flight') }} AS f
    LEFT JOIN {{ ref('dim_flight_status') }} AS s ON f.flight_status_key = s.flight_status_key
    LEFT JOIN {{ ref('dim_plane') }} AS p ON f.plane_key = p.plane_key
    LEFT JOIN {{ ref('dim_dest_airport') }} AS d ON f.dest_airport_key = d.airport_key
),

arrival_percentiles AS (
    SELECT DISTINCT
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY arr_delay_min) OVER () AS median_arr_delay,
        PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY arr_delay_min) OVER () AS p95_arr_delay
    FROM {{ ref('fact_flight') }}
    WHERE arr_delay_min IS NOT NULL
),

actual AS (
    SELECT 'dim_date' AS metric, COUNT_BIG(*) AS actual FROM {{ ref('dim_date') }}
    UNION ALL SELECT 'dim_time_of_day', COUNT_BIG(*) FROM {{ ref('dim_time_of_day') }}
    UNION ALL SELECT 'dim_airline', COUNT_BIG(*) FROM {{ ref('dim_airline') }}
    UNION ALL SELECT 'dim_airport', COUNT_BIG(*) FROM {{ ref('dim_airport') }}
    UNION ALL SELECT 'dim_origin_airport', COUNT_BIG(*) FROM {{ ref('dim_origin_airport') }}
    UNION ALL SELECT 'dim_dest_airport', COUNT_BIG(*) FROM {{ ref('dim_dest_airport') }}
    UNION ALL SELECT 'dim_plane', COUNT_BIG(*) FROM {{ ref('dim_plane') }}
    UNION ALL SELECT 'dim_weather', COUNT_BIG(*) FROM {{ ref('dim_weather') }}
    UNION ALL SELECT 'dim_flight_status', COUNT_BIG(*) FROM {{ ref('dim_flight_status') }}
    UNION ALL SELECT 'inferred_airports', COUNT_BIG(*) FROM {{ ref('dim_airport') }} WHERE is_inferred = 1
    UNION ALL SELECT 'inferred_planes', COUNT_BIG(*) FROM {{ ref('dim_plane') }} WHERE is_inferred = 1
    UNION ALL SELECT 'unknown_plane_members', COUNT_BIG(*) FROM {{ ref('dim_plane') }} WHERE plane_key = -1
    UNION ALL SELECT 'unknown_weather_members', COUNT_BIG(*) FROM {{ ref('dim_weather') }} WHERE weather_key = -1
    UNION ALL
    SELECT m.metric, m.actual
    FROM fact_summary AS f
    LEFT JOIN arrival_percentiles AS p ON 1 = 1
    CROSS APPLY (VALUES
        ('fact_flight', f.fact_flight),
        ('duplicate_or_null_flight_keys', f.duplicate_or_null_flight_keys),
        ('unknown_plane_flights', f.unknown_plane_flights),
        ('inferred_plane_flights', f.inferred_plane_flights),
        ('inferred_destination_flights', f.inferred_destination_flights),
        ('unknown_weather_flights', f.unknown_weather_flights),
        ('flights_with_plane_age', f.flights_with_plane_age),
        ('on_time', f.on_time),
        ('late', f.late),
        ('departed_no_arrival', f.departed_no_arrival),
        ('cancelled', f.cancelled),
        ('arrival_count', f.arrival_count),
        ('departure_count', f.departure_count),
        ('on_time_pct', 100.0 * f.on_time / NULLIF(f.arrival_count, 0)),
        ('late_pct', 100.0 * f.late / NULLIF(f.arrival_count, 0)),
        ('cancelled_pct', 100.0 * f.cancelled / NULLIF(f.fact_flight, 0)),
        ('departure_late_pct', 100.0 * f.late_departures / NULLIF(f.departure_count, 0)),
        ('mean_arr_delay', f.mean_arr_delay),
        ('median_arr_delay', CAST(p.median_arr_delay AS DECIMAL(10, 2))),
        ('p95_arr_delay', CAST(p.p95_arr_delay AS DECIMAL(10, 2)))
    ) AS m(metric, actual)
),

expected AS (
    SELECT metric, expected
    FROM (VALUES
        ('fact_flight', 336776), ('duplicate_or_null_flight_keys', 0),
        ('dim_date', 365), ('dim_time_of_day', 24), ('dim_airline', 16),
        ('dim_airport', 107), ('dim_origin_airport', 107), ('dim_dest_airport', 107),
        ('dim_plane', 4044), ('dim_weather', 26115), ('dim_flight_status', 4),
        ('inferred_airports', 4), ('inferred_planes', 721),
        ('unknown_plane_members', 1), ('unknown_weather_members', 1),
        ('unknown_plane_flights', 2512), ('inferred_plane_flights', 50094),
        ('inferred_destination_flights', 7602), ('unknown_weather_flights', 1556),
        ('flights_with_plane_age', 278864),
        ('on_time', 247246), ('late', 80100), ('departed_no_arrival', 1175), ('cancelled', 8255),
        ('arrival_count', 327346), ('departure_count', 328521),
        ('on_time_pct', 75.53), ('late_pct', 24.47), ('cancelled_pct', 2.45),
        ('departure_late_pct', 22.19), ('mean_arr_delay', 6.90),
        ('median_arr_delay', -5), ('p95_arr_delay', 91)
    ) AS e(metric, expected)
)

SELECT e.metric,
       CAST(a.actual AS DECIMAL(14, 2)) AS actual,
       CAST(e.expected AS DECIMAL(14, 2)) AS expected
FROM expected AS e
LEFT JOIN actual AS a ON e.metric = a.metric
{% endmacro %}
