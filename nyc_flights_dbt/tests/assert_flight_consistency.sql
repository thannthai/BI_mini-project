
SELECT
    flight_key,
    flight_status_key,
    flight_count,
    is_cancelled,
    has_arrival_data,
    is_late,
    is_on_time

FROM {{ ref('fact_flight') }}

WHERE
    flight_count <> 1

    OR CAST(has_arrival_data AS INT)
       <> CAST(is_on_time AS INT)
          + CAST(is_late AS INT)

    OR (
        is_cancelled = 1
        AND (
            flight_status_key <> 4
            OR has_arrival_data <> 0
            OR dep_delay_min IS NOT NULL
            OR arr_delay_min IS NOT NULL
            OR air_time_min IS NOT NULL
        )
    )

    OR (
        flight_status_key = 3
        AND (
            dep_delay_min IS NULL
            OR air_time_min IS NOT NULL
        )
    )

    OR (
        flight_status_key = 1
        AND (
            arr_delay_min IS NULL
            OR arr_delay_min >= 15
        )
    )

    OR (
        flight_status_key = 2
        AND (
            arr_delay_min IS NULL
            OR arr_delay_min < 15
        )
    )
