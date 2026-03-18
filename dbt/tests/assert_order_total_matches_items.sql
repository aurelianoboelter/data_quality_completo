-- Teste singular dbt: falha se order_total não bater com a soma dos itens.
-- Tolerância de R$ 0,01 para evitar falsos positivos por arredondamento de float.
-- O seed insere ~3% com erro proposital — este teste DEVE detectar essas linhas.

WITH item_totals AS (
    SELECT
        order_id,
        ROUND(SUM(item_total)::numeric, 2) AS computed_total
    FROM {{ source('public', 'fct_order_items') }}
    GROUP BY order_id
),
orders AS (
    SELECT
        order_id,
        ROUND(order_total::numeric, 2) AS stored_total
    FROM {{ source('public', 'fct_orders') }}
)
SELECT
    o.order_id,
    o.stored_total,
    i.computed_total,
    ABS(o.stored_total - i.computed_total) AS diff
FROM orders o
INNER JOIN item_totals i USING (order_id)
WHERE ABS(o.stored_total - i.computed_total) > 0.01
ORDER BY diff DESC
