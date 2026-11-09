-- Read-only checks. Run AFTER the full load, or after all 12 incremental batches.
USE NYCFlightsBI;
GO
SELECT 'airlines' AS table_name,COUNT_BIG(*) AS actual_rows,16 AS expected_rows FROM staging.airlines
UNION ALL SELECT 'airports',COUNT_BIG(*),1458 FROM staging.airports
UNION ALL SELECT 'planes',COUNT_BIG(*),3322 FROM staging.planes
UNION ALL SELECT 'weather',COUNT_BIG(*),26115 FROM staging.weather
UNION ALL SELECT 'flights',COUNT_BIG(*),336776 FROM staging.flights;

-- Must return zero rows.
SELECT year,month,day,carrier,flight,origin,sched_dep_time,COUNT_BIG(*) AS n
FROM staging.flights
GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1;
SELECT origin,time_hour,COUNT_BIG(*) AS n FROM staging.weather
GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1;

-- Expected: 8255, 9430, 2512, 29, 150 respectively.
SELECT SUM(CASE WHEN dep_delay IS NULL THEN 1 ELSE 0 END) AS missing_dep_delay,
 SUM(CASE WHEN arr_delay IS NULL THEN 1 ELSE 0 END) AS missing_arr_delay,
 SUM(CASE WHEN tailnum IS NULL THEN 1 ELSE 0 END) AS missing_tailnum,
 SUM(CASE WHEN dep_time=2400 THEN 1 ELSE 0 END) AS dep_2400,
 SUM(CASE WHEN arr_time=2400 THEN 1 ELSE 0 END) AS arr_2400
FROM staging.flights;

-- Exactly one row is expected here IN STAGING. It is handled by TV2 in dbt.
SELECT origin,time_hour,wind_speed FROM staging.weather WHERE wind_speed>1000;

-- Expected unmatched weather count: 1556. NOT EXISTS prevents row multiplication.
SELECT COUNT_BIG(*) AS flights_without_weather FROM staging.flights f
WHERE NOT EXISTS (SELECT 1 FROM staging.weather w
                  WHERE w.origin=f.origin AND w.time_hour=f.time_hour);

SELECT year,month,COUNT_BIG(*) AS flights FROM staging.flights
GROUP BY year,month ORDER BY year,month;
SELECT year,month,COUNT_BIG(*) AS weather_rows FROM staging.weather
GROUP BY year,month ORDER BY year,month;

-- Informational diagnostics, NOT the official R1-R5 list (outline is missing).
SELECT 'invalid_month_flights' AS check_name,COUNT_BIG(*) AS bad_rows
FROM staging.flights WHERE month NOT BETWEEN 1 AND 12
UNION ALL SELECT 'invalid_hour_flights',COUNT_BIG(*) FROM staging.flights WHERE hour>23
UNION ALL SELECT 'invalid_humidity_weather',COUNT_BIG(*) FROM staging.weather WHERE humid<0 OR humid>100;

SELECT * FROM meta.data_flow ORDER BY data_flow_key;
SELECT TOP (100) * FROM meta.event_log ORDER BY event_log_key DESC;
SELECT TOP (100) * FROM meta.ingest_error ORDER BY ingest_error_key DESC;
