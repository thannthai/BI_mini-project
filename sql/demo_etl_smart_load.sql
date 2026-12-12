-- Read-only. Select the demo database in SSMS before running.
SET NOCOUNT ON;
SELECT DB_NAME() AS database_name,
       (SELECT COUNT_BIG(*) FROM staging.airlines) AS airlines,
       (SELECT COUNT_BIG(*) FROM staging.airports) AS airports,
       (SELECT COUNT_BIG(*) FROM staging.planes) AS planes,
       (SELECT COUNT_BIG(*) FROM staging.weather) AS weather,
       (SELECT COUNT_BIG(*) FROM staging.flights) AS flights;

-- After the duplicate-carrier demo, the candidate has 15 distinct carriers, staging has 16.
SELECT 'published' AS snapshot_type, COUNT(*) AS row_count, COUNT(DISTINCT carrier) AS distinct_carriers
FROM staging.airlines
UNION ALL
SELECT 'candidate',COUNT(*),COUNT(DISTINCT carrier) FROM staging.airlines_full;

SELECT flow_name,lset,cet,last_status_key,last_rows_inserted
FROM meta.data_flow WHERE flow_name IN ('inc_weather','inc_flights');

-- Month order in each mask is January to December. 1 = reload, 0 = skip.
SELECT TOP (12) event_log_key,event_at_utc,message
FROM meta.event_log
WHERE message LIKE '%monthly data | Jan-Dec=%' OR message LIKE 'SKIP %: identical SHA-256'
ORDER BY event_log_key DESC;

SELECT TOP (30) e.event_log_key,e.batch_start,d.flow_name,e.rows_read,e.rows_inserted,
       JSON_VALUE(j.payload,'$.rows_updated') AS rows_updated,
       JSON_VALUE(j.payload,'$.rows_unchanged') AS rows_unchanged
FROM meta.event_log e
JOIN meta.data_flow d ON d.data_flow_key=e.data_flow_key
CROSS APPLY (VALUES(CASE WHEN ISJSON(e.message)=1 THEN e.message END)) j(payload)
WHERE d.flow_name LIKE 'inc[_]%' AND e.event_type_key=2 AND e.status_key=2
ORDER BY e.event_log_key DESC;

SELECT carrier,flight,origin,dep_delay FROM staging.flights
WHERE year=2013 AND month=1 AND day=1 AND carrier='UA' AND flight=1545
  AND origin='EWR' AND sched_dep_time=515;

SELECT TOP (8) event_log_key,event_at_utc,run_id,LEFT(message,420) AS error_detail
FROM meta.event_log WHERE event_type_key=3 ORDER BY event_log_key DESC;

SELECT source_key,LEFT(sha256,12) AS digest_prefix,applied_at_utc,run_id
FROM meta.file_registry ORDER BY source_key;
