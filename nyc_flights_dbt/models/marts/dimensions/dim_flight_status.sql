
SELECT
    CAST(flight_status_key AS TINYINT)
        AS flight_status_key,

    status_code,
    status_name,

    CAST(has_departed AS BIT) AS has_departed,
    CAST(has_arrival_data AS BIT) AS has_arrival_data

FROM (
    VALUES
    (
        1, 'on_time',
        N'On Time', 1, 1
    ),
    (
        2, 'late',
        N'Late', 1, 1
    ),
    (
        3, 'departed_no_arrival',
        N'Departed Without Arrival Data', 1, 0
    ),
    (
        4, 'cancelled',
        N'Cancelled', 0, 0
    )
) AS s(
    flight_status_key,
    status_code,
    status_name,
    has_departed,
    has_arrival_data
)
