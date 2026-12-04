WITH used_airports AS (
    SELECT origin AS faa FROM {{ ref('stg_flights') }}
    UNION
    SELECT dest FROM {{ ref('stg_flights') }}
),

expected_airports AS (
    SELECT
        u.faa,
        CAST(CASE WHEN a.faa IS NULL THEN 1 ELSE 0 END AS BIT) AS is_inferred
    FROM used_airports AS u
    LEFT JOIN {{ ref('stg_airports') }} AS a ON u.faa = a.faa
),

used_tailnums AS (
    SELECT tailnum FROM {{ ref('stg_planes') }}
    UNION
    SELECT tailnum FROM {{ ref('stg_flights') }} WHERE tailnum IS NOT NULL
),

expected_planes AS (
    SELECT
        t.tailnum,
        CAST(CASE WHEN p.tailnum IS NULL THEN 1 ELSE 0 END AS BIT) AS is_inferred
    FROM used_tailnums AS t
    LEFT JOIN {{ ref('stg_planes') }} AS p ON t.tailnum = p.tailnum
)

SELECT 'dim_airport' AS dimension_name, COALESCE(e.faa, a.faa) AS member_code
FROM expected_airports AS e
FULL OUTER JOIN {{ ref('dim_airport') }} AS a ON e.faa = a.faa
WHERE e.faa IS NULL OR a.faa IS NULL OR a.airport_key = -1
   OR a.is_inferred <> e.is_inferred
   OR (a.is_inferred = 1 AND (
       a.airport_name IS NOT NULL OR a.latitude IS NOT NULL OR a.longitude IS NOT NULL
       OR a.altitude IS NOT NULL OR a.tz IS NOT NULL OR a.dst IS NOT NULL OR a.tzone IS NOT NULL
   ))

UNION ALL

SELECT 'dim_plane', COALESCE(e.tailnum, p.tailnum)
FROM expected_planes AS e
FULL OUTER JOIN (
    SELECT * FROM {{ ref('dim_plane') }} WHERE plane_key <> -1
) AS p ON e.tailnum = p.tailnum
WHERE e.tailnum IS NULL OR p.tailnum IS NULL OR p.is_inferred <> e.is_inferred
   OR (p.is_inferred = 1 AND (
       p.manufacture_year IS NOT NULL OR p.age_in_2013 IS NOT NULL OR p.age_group IS NOT NULL
       OR p.type IS NOT NULL OR p.manufacturer IS NOT NULL OR p.model IS NOT NULL
       OR p.engines IS NOT NULL OR p.seats IS NOT NULL OR p.engine IS NOT NULL
   ))

UNION ALL

SELECT 'dim_plane', 'UNKNOWN'
FROM {{ ref('dim_plane') }}
WHERE plane_key = -1 AND tailnum = 'UNKNOWN' AND is_inferred = 0
HAVING COUNT_BIG(*) <> 1
