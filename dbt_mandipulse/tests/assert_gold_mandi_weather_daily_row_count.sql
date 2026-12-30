WITH gold_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ ref('mandi_weather_daily') }}
),
silver_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ ref('mandi_prices') }}
)
SELECT
    gold_cnt.cnt AS gold_rows,
    silver_cnt.cnt AS silver_mandi_rows
FROM gold_cnt
CROSS JOIN silver_cnt
WHERE gold_cnt.cnt <> silver_cnt.cnt