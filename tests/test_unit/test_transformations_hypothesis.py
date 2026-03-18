"""
Testes baseados em propriedades (property-based testing) com Hypothesis.

Em vez de escrever casos manualmente, o Hypothesis gera centenas de entradas
aleatórias e verifica se as PROPRIEDADES da função sempre valem.
Isso detecta edge cases que você nunca pensaria em testar manualmente.

Rode com: pytest tests/test_unit/test_transformations_hypothesis.py -v
"""

import pandas as pd
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st
from hypothesis.extra.pandas import column, data_frames

from src.transformations.orders import (
    flag_suspicious_orders,
    normalize_order_status,
    filter_orders_by_status,
)

VALID_STATUSES = ["pending", "completed", "cancelled", "refunded"]

# Estratégia para gerar DataFrames de pedidos com dados variados
orders_strategy = data_frames(
    columns=[
        column("order_id", dtype=int),
        column("order_status", elements=st.sampled_from(
            VALID_STATUSES + ["PENDING", "COMPLETED", "INVALID", "  completed  "]
        )),
        column("order_total", elements=st.floats(min_value=0.0, max_value=1_000_000.0)),
    ],
    index=st.range_indexes(min_size=0, max_size=100),
)


class TestNormalizeStatusProperties:
    @given(orders_strategy)
    def test_output_always_lowercase_or_null(self, df):
        """Propriedade: todo status após normalização é minúsculo ou nulo."""
        result = normalize_order_status(df)
        non_null = result["order_status"].dropna()
        assert (non_null == non_null.str.lower()).all()

    @given(orders_strategy)
    def test_row_count_never_changes(self, df):
        """Propriedade: normalizar não deve adicionar nem remover linhas."""
        result = normalize_order_status(df)
        assert len(result) == len(df)

    @given(orders_strategy)
    def test_valid_statuses_never_become_null(self, df):
        """Propriedade: statuses já válidos (minúsculos) nunca devem virar nulo."""
        # Cria um df só com statuses válidos em minúsculo
        valid_df = df.copy()
        valid_df["order_status"] = valid_df["order_status"].str.lower()
        valid_df = valid_df[valid_df["order_status"].isin(VALID_STATUSES)]
        assume(len(valid_df) > 0)

        result = normalize_order_status(valid_df)
        assert result["order_status"].notna().all()


class TestFlagSuspiciousProperties:
    @given(
        orders_strategy,
        st.floats(min_value=0.0, max_value=500_000.0),
    )
    def test_column_always_added(self, df, threshold):
        """Propriedade: is_suspicious sempre existe no resultado."""
        result = flag_suspicious_orders(df, threshold=threshold)
        assert "is_suspicious" in result.columns

    @given(
        orders_strategy,
        st.floats(min_value=0.0, max_value=500_000.0),
    )
    def test_suspicious_count_never_negative(self, df, threshold):
        """Propriedade: contagem de suspeitos nunca é negativa."""
        result = flag_suspicious_orders(df, threshold=threshold)
        assert result["is_suspicious"].sum() >= 0

    @given(
        orders_strategy,
        st.floats(min_value=0.0, max_value=500_000.0),
    )
    def test_lower_threshold_more_suspicious(self, df, threshold):
        """Propriedade: threshold menor → mesmo número ou mais pedidos suspeitos."""
        result_low = flag_suspicious_orders(df, threshold=threshold * 0.5)
        result_high = flag_suspicious_orders(df, threshold=threshold)
        assert result_low["is_suspicious"].sum() >= result_high["is_suspicious"].sum()
