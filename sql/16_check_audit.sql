USE NYCFlightsBI;
GO

SELECT TOP (50)
    e.event_log_key,
    e.run_id,
    p.package_name,
    d.flow_name,
    et.event_code,
    s.status_code,
    e.event_at_utc,
    e.rows_inserted,
    e.message
FROM meta.event_log AS e
JOIN meta.package AS p
    ON e.package_key = p.package_key
LEFT JOIN meta.data_flow AS d
    ON e.data_flow_key = d.data_flow_key
JOIN meta.event_type AS et
    ON e.event_type_key = et.event_type_key
JOIN meta.status AS s
    ON e.status_key = s.status_key
WHERE p.package_name = 'dbt_nyc_flights'
ORDER BY e.event_log_key DESC;

--Kiểm tra danh sách data flow của dbt
SELECT
    d.flow_name,
    d.target_table,
    d.load_mode,
    s.status_code AS last_status,
    d.last_started_at_utc,
    d.last_finished_at_utc
FROM meta.data_flow AS d
JOIN meta.package AS p
    ON d.package_key = p.package_key
LEFT JOIN meta.status AS s
    ON d.last_status_key = s.status_key
WHERE p.package_name = 'dbt_nyc_flights'
ORDER BY d.flow_name;