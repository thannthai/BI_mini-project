
SELECT
    year,
    month,
    day,

    dep_time,
    sched_dep_time,
    dep_delay,

    arr_time,
    sched_arr_time,
    arr_delay,

    carrier,
    flight,
    tailnum,
    origin,
    dest,

    air_time,
    distance,

    hour,
    minute,
    time_hour AS time_hour_utc,

    DATEFROMPARTS(
        year,
        month,
        day
    ) AS flight_date,

    CASE
        WHEN dep_time IS NULL THEN 4
        WHEN arr_delay IS NULL THEN 3
        WHEN arr_delay >= 15 THEN 2
        ELSE 1
    END AS flight_status_key

FROM {{ source('nyc_staging', 'flights') }}
