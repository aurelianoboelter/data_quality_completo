-- Teste singular dbt: falha se existir algum pedido com receita negativa.
-- dbt considera que um teste FALHOU quando a query retorna linhas.
-- Ou seja: se não há linhas negativas, a query retorna 0 linhas → teste PASSA.

SELECT
    order_id,
    order_total
FROM {{ source('public', 'fct_orders') }}
WHERE order_total < 0
