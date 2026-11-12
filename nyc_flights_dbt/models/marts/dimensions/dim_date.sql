
WITH dates AS (
    SELECT DISTINCT
        flight_date
    FROM {{ ref('stg_flights') }}
),

final AS (
    SELECT
        CAST(
            CONVERT(CHAR(8), flight_date, 112)
            AS INT
        ) AS date_key,

        flight_date AS full_date,

        YEAR(flight_date) AS year,
        DATEPART(QUARTER, flight_date) AS quarter,
        MONTH(flight_date) AS month,

        DATENAME(MONTH, flight_date) AS month_name,
        DAY(flight_date) AS day_of_month,

        -- Monday = 1, Sunday = 7
        CAST(
            DATEDIFF(DAY, '19000101', flight_date) % 7 + 1
            AS TINYINT
        ) AS day_of_week,

        DATENAME(WEEKDAY, flight_date) AS day_name,

        CAST(
            CASE
                WHEN DATEDIFF(
                    DAY, '19000101', flight_date
                ) % 7 IN (5, 6)
                THEN 1
                ELSE 0
            END AS BIT
        ) AS is_weekend,

        DATEPART(ISO_WEEK, flight_date) AS week_of_year

    FROM dates
)

SELECT *
FROM final
