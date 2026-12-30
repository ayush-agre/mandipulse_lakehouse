SELECT
    district,
    weather_date,
    COUNT(*) AS duplicate_count
FROM {{ ref('weather_daily')}}
GROUP BY district, weather_date
HAVING COUNT(*) > 1