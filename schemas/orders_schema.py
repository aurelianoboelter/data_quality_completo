"""
Schema Pandera para a tabela fct_orders.

Pandera usa DataFrameSchema para declarar "contratos" sobre DataFrames.
Ao chamar orders_schema.validate(df), cada coluna e check é avaliado —
se algum falhar, uma SchemaError é levantada com detalhes do problema.
"""

import pandera as pa
from pandera import Column, Check, DataFrameSchema

# Statuses válidos para um pedido. Qualquer outro valor viola o contrato.
VALID_STATUSES = {"pending", "completed", "cancelled", "refunded"}

orders_schema = DataFrameSchema(
    columns={
        "order_id": Column(
            dtype=int,
            checks=[
                Check.greater_than(0, error="order_id deve ser positivo"),
            ],
            nullable=False,
            unique=True,
        ),
        "user_id": Column(
            dtype=int,
            checks=[
                Check.greater_than(0, error="user_id deve ser positivo"),
            ],
            nullable=False,
        ),
        "order_date": Column(
            dtype="datetime64[ns]",
            checks=[
                # Pedidos não podem ter data futura (dados do passado/presente apenas)
                Check(
                    lambda s: s <= pa.Timestamp.now(),
                    element_wise=False,
                    error="order_date não pode ser data futura",
                ),
            ],
            nullable=False,
        ),
        "order_total": Column(
            dtype=float,
            checks=[
                Check.greater_than_or_equal_to(0.0, error="order_total não pode ser negativo"),
                Check.less_than(1_000_000.0, error="order_total suspeito (> 1M)"),
            ],
            nullable=False,
        ),
        "order_status": Column(
            dtype=str,
            checks=[
                Check(
                    lambda s: s.isin(VALID_STATUSES),
                    element_wise=False,
                    error=f"order_status deve ser um de {VALID_STATUSES}",
                ),
            ],
            nullable=False,
        ),
    },
    # Colunas extras no DataFrame são permitidas (não bloqueiam a validação)
    strict=False,
    # Nome para mensagens de erro mais legíveis
    name="fct_orders",
)
