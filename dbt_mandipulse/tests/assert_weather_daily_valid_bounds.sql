SELECT
    district,
    weather_date,
    temp_min_c,
    temp_max_c,
    rain_mm
FROM {{ ref('weather_daily') }}
WHERE temp_min_c > temp_max_c OR
      temp_min_c < -10 OR 
      temp_max_c > 55 OR
      rain_mm < 0