{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key=[
            'arrival_date',
            'state',
            'district',
            'market',
            'commodity',
            'variety',
            'grade'
        ]
    )
}}

WITH cleaned AS (
    SELECT
        TRY_TO_DATE(NULLIF(TRIM(b.arrival_date), ''), 'dd/MM/yyyy') AS arrival_date,
        TRIM(b.commodity) AS commodity,
        TRIM(b.grade) AS grade,
        REPLACE(TRIM(b.market), 'Chattrapati', 'Chhatrapati') AS market,
        TRY_CAST(NULLIF(TRIM(b.max_price), '') AS DECIMAL(12, 2)) AS max_price,
        TRY_CAST(NULLIF(TRIM(b.min_price), '') AS DECIMAL(12, 2)) AS min_price,
        TRY_CAST(NULLIF(TRIM(b.modal_price), '') AS DECIMAL(12, 2)) AS modal_price,
        TRIM(b.state) AS state,
        TRIM(b.variety) AS variety,
        TRIM(COALESCE(m.standard_district, b.district)) AS district,
        b._rescued_data,
        CURRENT_TIMESTAMP() AS updated_at
    FROM {{ source('bronze', 'mandi_raw') }} AS b
    LEFT JOIN {{ ref('district_mapping') }} AS m
        ON TRIM(LOWER(b.district)) = TRIM(LOWER(m.raw_district))
),

ranked AS (
    SELECT
        arrival_date,
        commodity,
        grade,
        market,
        max_price,
        min_price,
        modal_price,
        state,
        variety,
        district,
        updated_at,
        ROW_NUMBER() OVER (
            PARTITION BY
                arrival_date,
                commodity,
                district,
                grade,
                market,
                state,
                variety
            ORDER BY
                CASE WHEN _rescued_data IS NULL THEN 0 ELSE 1 END,
                modal_price DESC
        ) AS rn
    FROM cleaned
    WHERE max_price IS NOT NULL
      AND min_price IS NOT NULL
      AND modal_price IS NOT NULL
      AND max_price > 0
      AND min_price > 0
      AND modal_price > 0
      AND modal_price >= min_price
      AND max_price >= min_price
)

SELECT
    arrival_date,
    commodity,
    grade,
    market,
    max_price,
    min_price,
    modal_price,
    state,
    variety,
    district,
    updated_at
FROM ranked
WHERE rn = 1