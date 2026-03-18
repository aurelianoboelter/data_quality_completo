-- Teste singular dbt: falha se algum dia dos últimos 30 dias
-- tiver menos de 10 pedidos (indica problema de pipeline/carga).

WITH daily_counts AS (
    SELECT
        order_date::date AS order_day,
        COUNT(*)         AS order_count
    FROM {{ source('public', 'fct_orders') }}
    WHERE order_date >= CURRENT_DATE - INTERVAL '30 days'
    GROUP BY order_date::date
)
SELECT
    order_day,
    order_count
FROM daily_counts
WHERE order_count < 10
