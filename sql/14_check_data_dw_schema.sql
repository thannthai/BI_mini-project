
USE NYCFlightsBI;
GO

--Kiem tra so luong ban ghi trong cac bang trong schema dw
SELECT 'dim_date' AS table_name, COUNT(*) AS total_rows
FROM dw.dim_date
UNION ALL
SELECT 'dim_time_of_day', COUNT(*) FROM dw.dim_time_of_day
UNION ALL
SELECT 'dim_airline', COUNT(*) FROM dw.dim_airline
UNION ALL
SELECT 'dim_airport', COUNT(*) FROM dw.dim_airport
UNION ALL
SELECT 'dim_plane', COUNT(*) FROM dw.dim_plane
UNION ALL
SELECT 'dim_weather', COUNT(*) FROM dw.dim_weather
UNION ALL
SELECT 'dim_flight_status', COUNT(*) FROM dw.dim_flight_status
UNION ALL
SELECT 'fact_flight', COUNT(*) FROM dw.fact_flight;


--Kiem tra so luong ban ghi trong bang fact_flight theo flight_status
SELECT
    s.status_code,
    COUNT(*) AS total_flights
FROM dw.fact_flight AS f
JOIN dw.dim_flight_status AS s
    ON f.flight_status_key = s.flight_status_key
GROUP BY s.status_code
ORDER BY s.status_code;


--Kiem tra KPI nghiep vu tren bang fact_flight
SELECT
    COUNT(*) AS total_flights,

    SUM(CASE WHEN flight_status_key = 1
        THEN 1 ELSE 0 END) AS on_time_flights,

    SUM(CASE WHEN flight_status_key = 2
        THEN 1 ELSE 0 END) AS late_flights,

    SUM(CASE WHEN flight_status_key = 4
        THEN 1 ELSE 0 END) AS cancelled_flights,

    CAST(
        100.0 * SUM(CASE WHEN flight_status_key = 1
            THEN 1 ELSE 0 END)
        / NULLIF(COUNT(arr_delay_min), 0)
        AS DECIMAL(8, 2)
    ) AS on_time_rate_pct,

    CAST(
        100.0 * SUM(CASE WHEN flight_status_key = 2
            THEN 1 ELSE 0 END)
        / NULLIF(COUNT(arr_delay_min), 0)
        AS DECIMAL(8, 2)
    ) AS late_rate_pct,

    CAST(
        100.0 * SUM(CASE WHEN flight_status_key = 4
            THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0)
        AS DECIMAL(8, 2)
    ) AS cancellation_rate_pct,

    CAST(AVG(CAST(arr_delay_min AS FLOAT))
        AS DECIMAL(10, 2)) AS avg_arr_delay_min

FROM dw.fact_flight;


-- 1. Các khóa không tìm được dữ liệu tham chiếu
SELECT
    SUM(CASE WHEN plane_key = -1
        THEN 1 ELSE 0 END) AS unknown_plane,

    SUM(CASE WHEN weather_key = -1
        THEN 1 ELSE 0 END) AS unknown_weather,

    SUM(CASE WHEN dest_airport_key = -1
        THEN 1 ELSE 0 END) AS unknown_destination
FROM dw.fact_flight;

-- 2. Kiểm tra khóa fact trùng
SELECT
    flight_key,
    COUNT(*) AS duplicate_count
FROM dw.fact_flight
GROUP BY flight_key
HAVING COUNT(*) > 1;

-- 3. Kiểm tra số khóa fact bị NULL
SELECT COUNT(*) AS null_flight_keys
FROM dw.fact_flight
WHERE flight_key IS NULL;

