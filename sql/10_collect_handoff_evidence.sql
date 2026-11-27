-- Read-only. Returns one JSON document with actual SQL Server evidence.
USE NYCFlightsBI;
GO
SET NOCOUNT ON;

DECLARE @ResetEventKey BIGINT=(SELECT MAX(l.event_log_key)
 FROM meta.event_log l JOIN meta.package p ON p.package_key=l.package_key
 WHERE p.package_name='02_IncrementalLoad.dtsx' AND l.event_type_key=4
   AND l.status_key=2 AND l.message LIKE N'DEMO_RESET:%');

SELECT
 CONVERT(VARCHAR(33),SYSUTCDATETIME(),126) AS collected_at_utc,
 @@SERVERNAME AS server_name,DB_NAME() AS database_name,
 CONVERT(VARCHAR(100),SERVERPROPERTY('ProductVersion')) AS sql_server_version,
 CONVERT(VARCHAR(200),SERVERPROPERTY('Edition')) AS sql_server_edition,
 JSON_QUERY((SELECT * FROM (
  SELECT 'airlines' AS table_name,COUNT_BIG(*) AS actual_rows,16 AS expected_rows FROM staging.airlines
  UNION ALL SELECT 'airports',COUNT_BIG(*),1458 FROM staging.airports
  UNION ALL SELECT 'planes',COUNT_BIG(*),3322 FROM staging.planes
  UNION ALL SELECT 'weather',COUNT_BIG(*),26115 FROM staging.weather
  UNION ALL SELECT 'flights',COUNT_BIG(*),336776 FROM staging.flights
  ) AS counts FOR JSON PATH
 )) AS row_counts,
 JSON_QUERY((SELECT flow_name,lset,cet,last_status_key,last_rows_inserted,
                  last_started_at_utc,last_finished_at_utc
             FROM meta.data_flow WHERE flow_name IN ('inc_weather','inc_flights')
             ORDER BY flow_name FOR JSON PATH,INCLUDE_NULL_VALUES)) AS checkpoints,
 JSON_QUERY((
  SELECT b.batch_month,b.batch_start,b.batch_end_exclusive,
    (SELECT COUNT_BIG(*) FROM staging.weather w WHERE w.year=2013 AND w.month=b.batch_month) AS actual_weather,
    b.expected_weather,
    (SELECT COUNT_BIG(*) FROM staging.flights f WHERE f.year=2013 AND f.month=b.batch_month) AS actual_flights,
    b.expected_flights
  FROM meta.batch_control b ORDER BY b.batch_month FOR JSON PATH
 )) AS monthly_counts,
 JSON_QUERY((SELECT * FROM (
  SELECT 'weather_target_minus_snapshot' AS check_name,COUNT_BIG(*) AS different_rows
  FROM (SELECT * FROM staging.weather EXCEPT SELECT * FROM demo_backup.weather_full) q
  UNION ALL SELECT 'weather_snapshot_minus_target',COUNT_BIG(*)
  FROM (SELECT * FROM demo_backup.weather_full EXCEPT SELECT * FROM staging.weather) q
  UNION ALL SELECT 'flights_target_minus_snapshot',COUNT_BIG(*)
  FROM (SELECT * FROM staging.flights EXCEPT SELECT * FROM demo_backup.flights_full) q
  UNION ALL SELECT 'flights_snapshot_minus_target',COUNT_BIG(*)
  FROM (SELECT * FROM demo_backup.flights_full EXCEPT SELECT * FROM staging.flights) q
  ) AS differences FOR JSON PATH
 )) AS set_differences,
 JSON_QUERY((SELECT * FROM (
  SELECT 'weather' AS table_name,COUNT_BIG(*) AS duplicate_groups
  FROM (SELECT origin,time_hour FROM staging.weather GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1) q
  UNION ALL SELECT 'flights',COUNT_BIG(*)
  FROM (SELECT year,month,day,carrier,flight,origin,sched_dep_time FROM staging.flights
        GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1) q
  ) AS duplicates FOR JSON PATH
 )) AS duplicate_keys,
 JSON_QUERY((SELECT * FROM (
  SELECT 'missing_dep_delay' AS metric,COUNT_BIG(CASE WHEN dep_delay IS NULL THEN 1 END) AS observed FROM staging.flights
  UNION ALL SELECT 'missing_arr_delay',COUNT_BIG(CASE WHEN arr_delay IS NULL THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'missing_tailnum',COUNT_BIG(CASE WHEN tailnum IS NULL THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'dep_time_2400',COUNT_BIG(CASE WHEN dep_time=2400 THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'arr_time_2400',COUNT_BIG(CASE WHEN arr_time=2400 THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'negative_dep_delay',COUNT_BIG(CASE WHEN dep_delay<0 THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'negative_arr_delay',COUNT_BIG(CASE WHEN arr_delay<0 THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'literal_NA_tailnum',COUNT_BIG(CASE WHEN tailnum='NA' THEN 1 END) FROM staging.flights
  UNION ALL SELECT 'missing_manufacture_year',COUNT_BIG(CASE WHEN manufacture_year IS NULL THEN 1 END) FROM staging.planes
  UNION ALL SELECT 'missing_plane_speed',COUNT_BIG(CASE WHEN speed IS NULL THEN 1 END) FROM staging.planes
  UNION ALL SELECT 'missing_temp',COUNT_BIG(CASE WHEN temp IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_dewp',COUNT_BIG(CASE WHEN dewp IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_humid',COUNT_BIG(CASE WHEN humid IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_wind_dir',COUNT_BIG(CASE WHEN wind_dir IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_wind_speed',COUNT_BIG(CASE WHEN wind_speed IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_wind_gust',COUNT_BIG(CASE WHEN wind_gust IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'missing_pressure',COUNT_BIG(CASE WHEN pressure IS NULL THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'wind_speed_above_200_retained',COUNT_BIG(CASE WHEN wind_speed>200 THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'wind_speed_above_1000_retained',COUNT_BIG(CASE WHEN wind_speed>1000 THEN 1 END) FROM staging.weather
  UNION ALL SELECT 'invalid_hhmm',COUNT_BIG(*) FROM staging.flights f
    CROSS APPLY (VALUES(f.dep_time),(f.sched_dep_time),(f.arr_time),(f.sched_arr_time)) t(v)
    WHERE t.v IS NOT NULL AND (t.v<0 OR t.v>2400 OR (t.v/100>23 AND t.v<>2400) OR t.v%100>59)
  UNION ALL SELECT 'flights_without_weather',COUNT_BIG(*) FROM staging.flights f
    WHERE NOT EXISTS(SELECT 1 FROM staging.weather w WHERE w.origin=f.origin AND w.time_hour=f.time_hour)
  UNION ALL SELECT 'flights_with_unmatched_nonnull_tailnum',COUNT_BIG(*) FROM staging.flights f
    WHERE f.tailnum IS NOT NULL AND NOT EXISTS(SELECT 1 FROM staging.planes p WHERE p.tailnum=f.tailnum)
  UNION ALL SELECT 'flights_with_unmatched_destination',COUNT_BIG(*) FROM staging.flights f
    WHERE NOT EXISTS(SELECT 1 FROM staging.airports a WHERE a.faa=f.dest)
  ) AS observations FOR JSON PATH
 )) AS quality_observations,
 JSON_QUERY((
  SELECT p.package_name,s.run_id,s.event_at_utc AS started_at_utc,
         e.event_at_utc AS finished_at_utc,e.status_key AS end_status_key,
         (SELECT COUNT_BIG(*) FROM meta.ingest_error i WHERE i.run_id=s.run_id) AS conversion_error_rows
  FROM meta.package p
  OUTER APPLY(SELECT TOP(1) run_id,event_at_utc FROM meta.event_log l
              WHERE l.package_key=p.package_key AND l.event_type_key=1
                AND (p.package_name<>'02_IncrementalLoad.dtsx' OR l.batch_start IS NOT NULL)
              ORDER BY l.event_log_key DESC) s
  OUTER APPLY(SELECT TOP(1) event_at_utc,status_key FROM meta.event_log l
              WHERE l.run_id=s.run_id AND l.package_key=p.package_key AND l.event_type_key=2
                AND l.data_flow_key IS NULL ORDER BY l.event_log_key DESC) e
  WHERE p.package_name IN ('01_FullLoad.dtsx','02_IncrementalLoad.dtsx')
  FOR JSON PATH,INCLUDE_NULL_VALUES
 )) AS latest_logged_runs,
 JSON_QUERY((
  SELECT b.batch_month,
    COALESCE(SUM(CASE WHEN d.flow_name='inc_weather' THEN l.rows_inserted ELSE 0 END),0) AS new_weather,
    COALESCE(SUM(CASE WHEN d.flow_name='inc_flights' THEN l.rows_inserted ELSE 0 END),0) AS new_flights,
    COUNT(DISTINCT CASE WHEN d.flow_name IN ('inc_weather','inc_flights') THEN d.flow_name END) AS successful_flows
  FROM meta.batch_control b
  LEFT JOIN meta.event_log l ON l.event_log_key>@ResetEventKey AND l.event_type_key=2
    AND l.status_key=2 AND l.batch_start=b.batch_start
  LEFT JOIN meta.data_flow d ON d.data_flow_key=l.data_flow_key
  GROUP BY b.batch_month ORDER BY b.batch_month FOR JSON PATH
 )) AS demo_new_inserts,
 JSON_QUERY((SELECT TOP(12) i.run_id,i.source_file,i.error_code,i.error_column,
                    i.raw_payload,i.error_at_utc
             FROM meta.ingest_error i ORDER BY i.ingest_error_key DESC FOR JSON PATH)) AS row_error_examples,
 JSON_QUERY((SELECT TOP(12) p.package_name,l.run_id,l.batch_start,l.batch_end_exclusive,
                   l.event_at_utc,l.message
             FROM meta.event_log l JOIN meta.package p ON p.package_key=l.package_key
             WHERE l.event_type_key=3 ORDER BY l.event_log_key DESC FOR JSON PATH)) AS failure_examples,
 JSON_QUERY((SELECT TABLE_SCHEMA AS schema_name,TABLE_NAME AS table_name,
                    COLUMN_NAME AS column_name,DATA_TYPE AS data_type,
                    CHARACTER_MAXIMUM_LENGTH AS max_length,IS_NULLABLE AS nullable
             FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA IN ('staging','meta')
             ORDER BY TABLE_SCHEMA,TABLE_NAME,ORDINAL_POSITION FOR JSON PATH)) AS schema_contract
FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
