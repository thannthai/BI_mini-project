
SELECT
    tailnum,
    manufacture_year,
    type,

    CASE
        WHEN UPPER(LTRIM(RTRIM(manufacturer)))
             = 'AIRBUS INDUSTRIE'
        THEN 'AIRBUS'
        ELSE LTRIM(RTRIM(manufacturer))
    END AS manufacturer,

    model,
    engines,
    seats,
    engine,

    CASE
        WHEN manufacture_year IS NOT NULL
        THEN 2013 - manufacture_year
        ELSE NULL
    END AS age_in_2013

FROM {{ source('nyc_staging', 'planes') }}
