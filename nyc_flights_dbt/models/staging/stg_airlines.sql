
SELECT
    LTRIM(RTRIM(carrier)) AS carrier,
    LTRIM(RTRIM(name)) AS airline_name

FROM {{ source('nyc_staging', 'airlines') }}
