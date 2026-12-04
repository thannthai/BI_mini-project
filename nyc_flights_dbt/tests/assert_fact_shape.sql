WITH expected AS (
    SELECT column_name, data_type, max_length, allows_null
    FROM (VALUES
        ('flight_key', 'binary', 16, 0),
        ('date_key', 'int', 4, 0),
        ('sched_dep_hour_key', 'tinyint', 1, 0),
        ('airline_key', 'int', 4, 0),
        ('origin_airport_key', 'int', 4, 0),
        ('dest_airport_key', 'int', 4, 0),
        ('plane_key', 'int', 4, 0),
        ('weather_key', 'int', 4, 0),
        ('flight_status_key', 'tinyint', 1, 0),
        ('flight_number', 'smallint', 2, 0),
        ('sched_dep_time', 'smallint', 2, 0),
        ('dep_delay_min', 'smallint', 2, 1),
        ('arr_delay_min', 'smallint', 2, 1),
        ('air_time_min', 'smallint', 2, 1),
        ('distance_miles', 'smallint', 2, 0)
    ) AS c(column_name, data_type, max_length, allows_null)
),

actual AS (
    SELECT c.name AS column_name, t.name AS data_type, c.max_length, c.is_nullable
    FROM sys.columns AS c
    JOIN sys.types AS t ON c.user_type_id = t.user_type_id
    WHERE c.object_id = OBJECT_ID(N'{{ ref("fact_flight") }}', N'U')
)

SELECT
    e.column_name AS expected_column,
    a.column_name AS actual_column,
    e.data_type AS expected_type,
    a.data_type AS actual_type,
    e.allows_null AS expected_nullable,
    a.is_nullable AS actual_nullable
FROM expected AS e
FULL OUTER JOIN actual AS a ON e.column_name = a.column_name
WHERE e.column_name IS NULL
   OR a.column_name IS NULL
   OR e.data_type <> a.data_type
   OR e.max_length <> a.max_length
   OR e.allows_null <> a.is_nullable
