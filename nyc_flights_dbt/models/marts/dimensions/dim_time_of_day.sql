
WITH hours AS (
    SELECT hour_value
    FROM (
        VALUES
        (0), (1), (2), (3), (4), (5),
        (6), (7), (8), (9), (10), (11),
        (12), (13), (14), (15), (16), (17),
        (18), (19), (20), (21), (22), (23)
    ) AS t(hour_value)
)

SELECT
    CAST(hour_value AS TINYINT)
        AS sched_dep_hour_key,

    CAST(hour_value AS TINYINT) AS hour,

    CASE
        WHEN hour_value BETWEEN 0 AND 4
            THEN 'Night'
        WHEN hour_value BETWEEN 5 AND 11
            THEN 'Morning'
        WHEN hour_value BETWEEN 12 AND 17
            THEN 'Afternoon'
        ELSE 'Evening'
    END AS day_part

FROM hours
