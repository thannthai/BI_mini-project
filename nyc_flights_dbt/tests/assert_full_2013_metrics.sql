{{ config(enabled=var('full_2013', false)) }}

{{ flight_report_metrics() }}
WHERE a.actual IS NULL OR CAST(a.actual AS DECIMAL(14, 2)) <> e.expected
