SELECT
    arrival_date,
    state,
    district,
    market,
    commodity,
    variety,
    grade,
    COUNT(*) AS duplicate_count
FROM {{ ref('mandi_prices') }}
GROUP BY 
    arrival_date,
    state,
    district,
    market,
    commodity,
    variety,
    grade HAVING COUNT(*) > 1