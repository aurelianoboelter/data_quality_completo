"""
Testes unitários das transformações em src/transformations/orders.py.

Estes testes NÃO precisam de banco — usam DataFrames criados em memória.
Rode com: pytest tests/test_unit/ -v
"""

import pandas as pd
import pytest

from src.transformations.orders import (
    calculate_order_summary,
    filter_orders_by_status,
    flag_suspicious_orders,
    normalize_order_status,
)


# ─── Fixtures locais (sem banco) ─────────────────────────────────────────────

@pytest.fixture
def sample_orders():
    """DataFrame mínimo para testar as transformações."""
    return pd.DataFrame({
        "order_id": [1, 2, 3, 4, 5],
        "user_id": [10, 20, 30, 40, 50],
        "order_date": pd.to_datetime([
            "2024-01-01", "2024-01-01", "2024-01-02", "2024-01-02", "2024-01-03"
        ]),
        "order_total": [100.0, 200.0, 50.0, 15_000.0, 300.0],
        "order_status": ["completed", "PENDING", "cancelled", "completed", "refunded"],
    })


# ─── Testes: normalize_order_status ──────────────────────────────────────────

class TestNormalizeOrderStatus:
    def test_lowercase_conversion(self, sample_orders):
        result = normalize_order_status(sample_orders)
        assert result["order_status"].str.islower().all() or result["order_status"].isna().all()

    def test_invalid_status_becomes_null(self):
        df = pd.DataFrame({
            "order_id": [1],
            "order_status": ["INVALID_STATUS"],
        })
        result = normalize_order_status(df)
        assert result["order_status"].isna().all()

    def test_valid_statuses_preserved(self, sample_orders):
        result = normalize_order_status(sample_orders)
        valid = {"pending", "completed", "cancelled", "refunded"}
        non_null = result["order_status"].dropna()
        assert non_null.isin(valid).all()

    def test_does_not_mutate_original(self, sample_orders):
        original_status = sample_orders["order_status"].copy()
        normalize_order_status(sample_orders)
        pd.testing.assert_series_equal(sample_orders["order_status"], original_status)


# ─── Testes: filter_orders_by_status ─────────────────────────────────────────

class TestFilterOrdersByStatus:
    def test_returns_only_requested_status(self, sample_orders):
        df = normalize_order_status(sample_orders)
        result = filter_orders_by_status(df, "completed")
        assert (result["order_status"] == "completed").all()

    def test_empty_result_when_no_match(self, sample_orders):
        df = normalize_order_status(sample_orders)
        result = filter_orders_by_status(df, "pending")
        # "PENDING" vira "pending" após normalização → deve encontrar 1 registro
        assert len(result) == 1

    def test_does_not_mutate_original(self, sample_orders):
        df = normalize_order_status(sample_orders)
        original_len = len(df)
        filter_orders_by_status(df, "completed")
        assert len(df) == original_len


# ─── Testes: calculate_order_summary ─────────────────────────────────────────

class TestCalculateOrderSummary:
    def test_aggregation_columns_exist(self, sample_orders):
        result = calculate_order_summary(normalize_order_status(sample_orders))
        assert "order_count" in result.columns
        assert "total_revenue" in result.columns

    def test_total_orders_preserved(self, sample_orders):
        result = calculate_order_summary(normalize_order_status(sample_orders))
        assert result["order_count"].sum() == len(sample_orders)

    def test_total_revenue_preserved(self, sample_orders):
        result = calculate_order_summary(normalize_order_status(sample_orders))
        assert abs(result["total_revenue"].sum() - sample_orders["order_total"].sum()) < 0.01


# ─── Testes: flag_suspicious_orders ──────────────────────────────────────────

class TestFlagSuspiciousOrders:
    def test_flags_above_threshold(self, sample_orders):
        result = flag_suspicious_orders(sample_orders, threshold=10_000.0)
        # order_id=4 tem order_total=15000, deve ser suspeito
        suspicious = result[result["order_id"] == 4]
        assert suspicious["is_suspicious"].all()

    def test_does_not_flag_below_threshold(self, sample_orders):
        result = flag_suspicious_orders(sample_orders, threshold=10_000.0)
        normal = result[result["order_id"] != 4]
        assert not normal["is_suspicious"].any()

    def test_custom_threshold(self, sample_orders):
        result = flag_suspicious_orders(sample_orders, threshold=100.0)
        # order_id 2, 4, 5 têm total > 100
        assert result["is_suspicious"].sum() == 3
