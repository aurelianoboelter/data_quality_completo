-- Teste singular dbt: falha se existir algum pedido com data no futuro.
-- NOW() retorna o timestamp atual do banco Postgres.

SELECT
    order_id,
    order_date
FROM {{ source('public', 'fct_orders') }}
WHERE order_date > NOW()
