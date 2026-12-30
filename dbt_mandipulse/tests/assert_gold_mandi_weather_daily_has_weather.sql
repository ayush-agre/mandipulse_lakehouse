{{ config(severity='warn') }}

SELECT
    district,
    arrival_date,
    COUNT(*) AS missing_weather_rows
FROM {{ ref('mandi_weather_daily') }}
WHERE has_weather = FALSE
GROUP BY district, arrival_date