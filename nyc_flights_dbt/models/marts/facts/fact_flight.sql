
WITH flights AS (
    SELECT *
    FROM {{ ref('stg_flights') }}
),

final AS (
    SELECT
        -- Primary key: MD5 of the 7-column grain
        CAST(
            HASHBYTES(
                'MD5',
                CAST(
                    CONCAT(
                        f.year, '|',
                        f.month, '|',
                        f.day, '|',
                        f.carrier, '|',
                        f.flight, '|',
                        f.origin, '|',
                        f.sched_dep_time
                    ) AS VARCHAR(200)
                )
            ) AS BINARY(16)
        ) AS flight_key,

        -- Dimension foreign keys
        CAST(
            CONVERT(CHAR(8), f.flight_date, 112)
            AS INT
        ) AS date_key,

        CAST(f.hour AS TINYINT)
            AS sched_dep_hour_key,

        a.airline_key,

        COALESCE(
            origin_airport.airport_key, -1
        ) AS origin_airport_key,

        COALESCE(
            dest_airport.airport_key, -1
        ) AS dest_airport_key,

        COALESCE(
            p.plane_key, -1
        ) AS plane_key,

        COALESCE(
            w.weather_key, -1
        ) AS weather_key,

        CAST(f.flight_status_key AS TINYINT)
            AS flight_status_key,

        -- Degenerate dimensions
        f.flight AS flight_number,
        f.tailnum,
        f.dest AS dest_code,
        f.sched_dep_time,

        -- Original HHMM times
        f.dep_time,
        f.arr_time,
        f.sched_arr_time,

        -- Measures
        f.dep_delay AS dep_delay_min,
        f.arr_delay AS arr_delay_min,
        f.air_time AS air_time_min,
        f.distance AS distance_miles,

        CAST(1 AS TINYINT) AS flight_count,

        -- Business flags
        CAST(
            CASE
                WHEN f.flight_status_key = 4
                    THEN 1
                ELSE 0
            END AS BIT
        ) AS is_cancelled,

        CAST(
            CASE
                WHEN f.flight_status_key IN (1, 2)
                    THEN 1
                ELSE 0
            END AS BIT
        ) AS has_arrival_data,

        CAST(
            CASE
                WHEN f.flight_status_key = 2
                    THEN 1
                ELSE 0
            END AS BIT
        ) AS is_late,

        CAST(
            CASE
                WHEN f.flight_status_key = 1
                    THEN 1
                ELSE 0
            END AS BIT
        ) AS is_on_time

    FROM flights AS f

    LEFT JOIN {{ ref('dim_airline') }} AS a
        ON f.carrier = a.carrier

    LEFT JOIN {{ ref('dim_airport') }}
        AS origin_airport
        ON f.origin = origin_airport.faa

    LEFT JOIN {{ ref('dim_airport') }}
        AS dest_airport
        ON f.dest = dest_airport.faa

    LEFT JOIN {{ ref('dim_plane') }} AS p
        ON f.tailnum = p.tailnum

    LEFT JOIN {{ ref('dim_weather') }} AS w
        ON f.origin = w.origin
        AND f.time_hour_utc = w.time_hour_utc
)

SELECT *
FROM final
