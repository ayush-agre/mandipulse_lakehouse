SELECT
    arrival_date,
    district,
    market,
    commodity
FROM {{ ref('mandi_prices') }}
WHERE arrival_date > DATE_ADD(CURRENT_DATE(), 1)