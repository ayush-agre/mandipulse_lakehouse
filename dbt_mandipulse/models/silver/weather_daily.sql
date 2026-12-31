{{
    config(
        materialized='incremental',
        increamental_stratergy='merge',
        unique_key=['district', 'weather_date']
    )
}}

WITH cleaned AS (
    SELECT
        TRIM(COALESCE(d.standard_district, w.district)) AS district,
        TRY_TO_DATE(NULLIF(TRIM(w.weather_date), ''), 'yyyy-MM-dd') AS weather_date,
        TRY_CAST(NULLIF(TRIM(w.temp_max_c), '') AS DECIMAL(5, 2)) AS temp_max_c,
        TRY_CAST(NULLIF(TRIM(w.temp_min_c), '') AS DECIMAL(5, 2)) AS temp_min_c,
        TRY_CAST(NULLIF(TRIM(w.rain_mm), '') AS DECIMAL(6, 2)) AS rain_mm,
        w._rescued_data,
        CURRENT_TIMESTAMP() AS updated_at
    FROM {{ source('bronze', 'weather_raw') }} AS w LEFT JOIN {{ ref('district_mapping') }} AS d
    ON LOWER(TRIM(w.district)) = LOWER(TRIM(d.raw_district))
    WHERE NULLIF(TRIM(COALESCE(d.standard_district, w.district)), '') IS NOT NULL
        AND TRY_TO_DATE(NULLIF(TRIM(w.weather_date), ''), 'yyyy-MM-dd') IS NOT NULL
),

ranked AS (
    SELECT
        district,
        weather_date,
        temp_max_c,
        temp_min_c,
        rain_mm,
        updated_at,
        ROW_NUMBER() OVER(
            PARTITION BY district, weather_date ORDER BY 
                CASE WHEN _rescued_data IS NULL THEN 0 ELSE 1 END,
                CASE
                    WHEN temp_max_c IS NOT NULL
                    AND temp_min_c IS NOT NULL 
                    AND rain_mm IS NOT NULL
                    THEN 0
                    ELSE 1
                END,
                rain_mm DESC NULLS LAST
        ) AS rn 
        FROM cleaned 
     )

SELECT
    district,
    weather_date,
    temp_max_c,
    temp_min_c,
    rain_mm,
    updated_at
FROM ranked
WHERE rn = 1