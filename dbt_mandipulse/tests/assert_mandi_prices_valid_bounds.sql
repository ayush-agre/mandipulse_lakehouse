SELECT
    arrival_date,
    state,
    district,
    market,
    commodity,
    variety,
    grade,
    min_price,
    max_price,
    modal_price
FROM {{ ref('mandi_prices') }}
WHERE min_price <= 0
   OR max_price <= 0
   OR modal_price <= 0
   OR min_price > max_price
   OR modal_price < min_price
   OR modal_price > max_price