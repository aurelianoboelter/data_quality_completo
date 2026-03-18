"""
Schema Pandera para a view/query de receita diária agregada.

Valida propriedades estatísticas do agregado — não linha a linha.
O check de coeficiente de variação (CV) detecta anomalias grosseiras
na distribuição da receita diária.
"""

import pandera as pa
from pandera import Column, Check, DataFrameSchema

revenue_schema = DataFrameSchema(
    columns={
        "date": Column(
            dtype="datetime64[ns]",
            nullable=False,
            unique=True,
            description="Data de referência (um registro por dia)",
        ),
        "daily_revenue": Column(
            dtype=float,
            checks=[
                Check.greater_than_or_equal_to(0.0, error="Receita diária não pode ser negativa"),
                # Alerta se um único dia tiver receita absurdamente alta
                Check.less_than(10_000_000.0, error="Receita diária suspeita (> 10M)"),
            ],
            nullable=False,
        ),
        "transaction_count": Column(
            dtype=int,
            checks=[
                Check.greater_than(0, error="Dias sem transações não deveriam aparecer"),
            ],
            nullable=False,
        ),
    },
    # Check no nível do DataFrame (verifica o DataFrame inteiro, não por linha)
    checks=[
        Check(
            lambda df: df["daily_revenue"].std() / df["daily_revenue"].mean() < 3.0,
            error="Coeficiente de variação da receita muito alto — possível anomalia",
        ),
        Check(
            lambda df: len(df) >= 7,
            error="Devem existir ao menos 7 dias de dados para análise de receita",
        ),
    ],
    strict=False,
    name="daily_revenue",
)
