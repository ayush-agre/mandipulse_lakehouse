SELECT
    m.state,
    m.district,
    m.market,
    m.commodity,
    m.variety,
    m.grade,
    m.arrival_date,
    m.min_price,
    m.modal_price,
    m.max_price,
    (m.max_price - m.min_price) AS price_spread,
    w.rain_mm,
    w.temp_min_c,
    w.temp_max_c,
    (w.weather_date IS NOT NULL) AS has_weather,
    CURRENT_TIMESTAMP() AS gold_updated_at
FROM {{ ref('mandi_prices') }} AS m LEFT JOIN {{ ref('weather_daily') }} AS w
ON m.district = w.district AND m.arrival_date = w.weather_date 