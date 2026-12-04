-- Đặc trưng Q9 theo ngày New York, dựa trên bản bàn giao của TV4.
WITH flights_by_day AS (
    SELECT
        d.full_date,
        COUNT(*) AS flights,
        COUNT(CASE WHEN s.status_code = 'cancelled' THEN 1 END) AS cancelled_flights,
        COUNT(CASE WHEN s.status_code = 'late' THEN 1 END) AS late_flights,
        COUNT(CASE WHEN s.has_arrival_data = 1 THEN 1 END) AS flights_with_arrival
    FROM {{ ref('fact_flight') }} AS f
    JOIN {{ ref('dim_date') }} AS d ON d.date_key = f.date_key
    JOIN {{ ref('dim_flight_status') }} AS s ON s.flight_status_key = f.flight_status_key
    GROUP BY d.full_date
),

weather_by_day AS (
    SELECT
        DATEFROMPARTS(w.obs_year, w.obs_month, w.obs_day) AS full_date,
        AVG(CAST(CASE WHEN w.precip_in IS NULL THEN NULL
                      WHEN w.precip_in > 0 THEN 1 ELSE 0 END AS FLOAT)) AS rain_share,
        AVG(w.visib_mi) AS visib_mean,
        AVG(w.wind_speed_mph) AS wind_mean
    FROM {{ ref('dim_weather') }} AS w
    WHERE w.weather_key <> -1
    GROUP BY DATEFROMPARTS(w.obs_year, w.obs_month, w.obs_day)
)

SELECT
    f.full_date,
    f.flights,
    CAST(f.cancelled_flights AS FLOAT) / f.flights AS cancel_rate,
    CAST(f.late_flights AS FLOAT) / NULLIF(f.flights_with_arrival, 0) AS late_rate,
    w.rain_share,
    w.visib_mean,
    w.wind_mean,
    CAST(CASE WHEN w.full_date IS NULL THEN 0 ELSE 1 END AS BIT) AS has_weather
FROM flights_by_day AS f
LEFT JOIN weather_by_day AS w ON w.full_date = f.full_date
