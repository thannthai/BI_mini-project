/* Read-only validation AFTER all 12 monthly batches have committed.
   Expected target totals are the complete 2013 CSV snapshot.
   The snapshot tables were created with the same columns as staging.
*/
USE NYCFlightsBI;
GO
SET NOCOUNT ON;

SELECT 'weather' AS table_name,COUNT_BIG(*) AS actual_rows,26115 AS expected_rows
FROM staging.weather
UNION ALL
SELECT 'flights',COUNT_BIG(*),336776 FROM staging.flights;

SELECT flow_name,lset,cet,last_status_key,last_rows_inserted
FROM meta.data_flow WHERE flow_name IN ('inc_weather','inc_flights');

-- Every row must say PASS: complete source coverage for each local month.
WITH weather_counts AS (
    SELECT month,COUNT_BIG(*) AS n FROM staging.weather WHERE year=2013 GROUP BY month
), flight_counts AS (
    SELECT month,COUNT_BIG(*) AS n FROM staging.flights WHERE year=2013 GROUP BY month
)
SELECT b.batch_month,
       COALESCE(w.n,0) AS actual_weather,b.expected_weather,
       COALESCE(f.n,0) AS actual_flights,b.expected_flights,
       CASE WHEN w.n=b.expected_weather AND f.n=b.expected_flights
            THEN 'PASS' ELSE 'FAIL' END AS result
FROM meta.batch_control b
LEFT JOIN weather_counts w ON w.month=b.batch_month
LEFT JOIN flight_counts f ON f.month=b.batch_month
ORDER BY b.batch_month;

-- All four values must be 0: compare every column in both directions.
SELECT 'weather: target minus snapshot' AS check_name,COUNT_BIG(*) AS different_rows
FROM (SELECT * FROM staging.weather EXCEPT SELECT * FROM demo_backup.weather_full) d
UNION ALL
SELECT 'weather: snapshot minus target',COUNT_BIG(*)
FROM (SELECT * FROM demo_backup.weather_full EXCEPT SELECT * FROM staging.weather) d
UNION ALL
SELECT 'flights: target minus snapshot',COUNT_BIG(*)
FROM (SELECT * FROM staging.flights EXCEPT SELECT * FROM demo_backup.flights_full) d
UNION ALL
SELECT 'flights: snapshot minus target',COUNT_BIG(*)
FROM (SELECT * FROM demo_backup.flights_full EXCEPT SELECT * FROM staging.flights) d;

-- Both queries must return no rows. These complement the set comparisons.
SELECT origin,time_hour,COUNT_BIG(*) AS n
FROM staging.weather GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1;
SELECT year,month,day,carrier,flight,origin,sched_dep_time,COUNT_BIG(*) AS n
FROM staging.flights
GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1;

-- Evidence of genuinely NEW inserts after the explicit demo reset.
-- Package END events are excluded from per-flow sums to avoid double counting.
DECLARE @PackageKey INT=(SELECT package_key FROM meta.package
                        WHERE package_name='02_IncrementalLoad.dtsx');
DECLARE @ResetEventKey BIGINT=(
    SELECT MAX(event_log_key) FROM meta.event_log
    WHERE package_key=@PackageKey AND event_type_key=4 AND status_key=2
      AND message LIKE N'DEMO_RESET:%'
);
IF @ResetEventKey IS NULL
    THROW 50301, 'No demo reset marker found; cannot isolate demo evidence', 1;

SELECT b.batch_month,b.batch_start,b.batch_end_exclusive,
       SUM(CASE WHEN d.flow_name='inc_weather' THEN COALESCE(l.rows_inserted,0) ELSE 0 END)
           AS newly_inserted_weather,
       b.expected_weather,
       SUM(CASE WHEN d.flow_name='inc_flights' THEN COALESCE(l.rows_inserted,0) ELSE 0 END)
           AS newly_inserted_flights,
       b.expected_flights,
       COUNT(DISTINCT CASE WHEN d.flow_name IN ('inc_weather','inc_flights')
                           THEN d.flow_name END) AS successful_flows
FROM meta.batch_control b
LEFT JOIN meta.event_log l
       ON l.package_key=@PackageKey AND l.event_log_key>@ResetEventKey
      AND l.event_type_key=2 AND l.status_key=2 AND l.batch_start=b.batch_start
LEFT JOIN meta.data_flow d ON d.data_flow_key=l.data_flow_key
GROUP BY b.batch_month,b.batch_start,b.batch_end_exclusive,
         b.expected_weather,b.expected_flights
ORDER BY b.batch_month;
