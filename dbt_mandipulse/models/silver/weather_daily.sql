{{
    config(
        materialized='incremental',
        increamental_stratergy='merge',
        unique_key=['district', 'weather_date']
    )
}}

WITH cleaned AS (
    SELECT
        TRIM(district) AS district,
        TRY_CAST(NULLIF(TRIM(weather_date), '') AS DATE) AS weather_date,
        TRY_CAST(NULLIF(TRIM(temp_max_c), '') AS DOUBLE) AS temp_max_c,
        TRY_CAST(NULLIF(TRIM(temp_min_c), '') AS DOUBLE) AS temp_min_c,
        TRY_CAST(NULLIF(TRIM(rain_mm), '') AS DOUBLE) AS rain_mm,
        _rescued_data
    FROM {{ source('bronze', 'weather_raw') }}
    WHERE NULLIF(TRIM(district), '') IS NOT NULL
        AND TRY_CAST(NULLIF(TRIM(weather_date), '') AS DATE) IS NOT NULL
),

deduped AS (
    SELECT
        district,
        weather_date,
        temp_max_c,
        temp_min_c,
        rain_mm,
        ROW_NUMBER() OVER(
            PARTITION BY district, weather_date ORDER BY 
                CASE WHEN _rescued_data IS NULL THEN 0 ELSE 1 END,
                CASE
                    WHEN temp_max_c IS NOT NULL
                    AND temp_min_c IS NOT NULL 
                    AND rain_mm IS NOT NULL
                    THEN 0
                    ELSE 1
                END
        ) AS rn 
        FROM cleaned 
     )

SELECT
    district,
    weather_date,
    temp_max_c,
    temp_min_c,
    rain_mm
FROM deduped
WHERE rn = 1