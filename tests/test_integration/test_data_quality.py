"""
Testes de integração de qualidade de dados — requerem banco Postgres rodando.

Para executar:
    export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
    pytest tests/test_integration/test_data_quality.py -v

Se DB_URL não estiver definido, todos os testes são automaticamente pulados
(via fixture db_connection em conftest.py).
"""

import pytest
import pandas as pd
import pandera as pa

from schemas.orders_schema import orders_schema
from schemas.revenue_schema import revenue_schema


# ─── Camada 1: Validação de schema (Pandera) ─────────────────────────────────

class TestOrdersDataQuality:
    def test_orders_schema_validation(self, orders_df):
        """
        Valida os pedidos dos últimos 7 dias contra o schema declarado.
        Falha com SchemaError detalhado se alguma coluna violar o contrato.
        """
        validated_df = orders_schema.validate(orders_df, lazy=True)
        assert len(validated_df) > 0, "Nenhum pedido encontrado nos últimos 7 dias"

    def test_orders_no_null_ids(self, orders_df):
        """order_id e user_id não devem ter nulos."""
        assert orders_df["order_id"].notna().all(), "order_id contém nulos"
        assert orders_df["user_id"].notna().all(), "user_id contém nulos"

    def test_orders_unique_ids(self, all_orders_df):
        """order_id deve ser único na tabela inteira."""
        duplicates = all_orders_df["order_id"].duplicated().sum()
        assert duplicates == 0, f"{duplicates} order_id(s) duplicados encontrados"

    def test_orders_no_future_dates(self, all_orders_df):
        """Nenhum pedido pode ter data no futuro."""
        now = pd.Timestamp.now()
        future_orders = all_orders_df[all_orders_df["order_date"] > now]
        assert len(future_orders) == 0, (
            f"{len(future_orders)} pedidos com data futura encontrados"
        )

    def test_orders_no_negative_total(self, all_orders_df):
        """order_total não pode ser negativo."""
        negative = all_orders_df[all_orders_df["order_total"] < 0]
        assert len(negative) == 0, f"{len(negative)} pedidos com total negativo"

    def test_orders_valid_statuses(self, all_orders_df):
        """order_status deve ser um dos valores válidos."""
        valid = {"pending", "completed", "cancelled", "refunded"}
        invalid = all_orders_df[~all_orders_df["order_status"].isin(valid)]
        assert len(invalid) == 0, (
            f"{len(invalid)} pedidos com status inválido: "
            f"{invalid['order_status'].unique().tolist()}"
        )


# ─── Camada 2: Integridade referencial ───────────────────────────────────────

class TestReferentialIntegrity:
    def test_orders_referential_integrity(self, all_orders_df, users_df):
        """
        Todo user_id em fct_orders deve existir em stg_users.
        O seed intencionalmente gera alguns user_ids inválidos (51-55)
        para que este teste detecte a anomalia.
        """
        valid_user_ids = set(users_df["user_id"])
        order_user_ids = set(all_orders_df["user_id"])
        invalid_users = order_user_ids - valid_user_ids
        assert len(invalid_users) == 0, (
            f"Encontrados {len(invalid_users)} user_id(s) sem usuário correspondente: "
            f"{invalid_users}"
        )

    def test_order_items_reference_valid_orders(self, order_items_df, all_orders_df):
        """Todo order_id em fct_order_items deve existir em fct_orders."""
        valid_order_ids = set(all_orders_df["order_id"])
        item_order_ids = set(order_items_df["order_id"])
        orphan_items = item_order_ids - valid_order_ids
        assert len(orphan_items) == 0, (
            f"{len(orphan_items)} itens sem pedido correspondente"
        )


# ─── Camada 3: Qualidade estatística da receita ───────────────────────────────

class TestRevenueDataQuality:
    def test_revenue_schema_validation(self, daily_revenue_df):
        """
        Valida propriedades estatísticas da receita diária.
        Falha se não houver ao menos 7 dias ou se o coeficiente de variação for alto.
        """
        revenue_schema.validate(daily_revenue_df)

    def test_revenue_no_zero_transaction_days(self, daily_revenue_df):
        """Dias listados devem ter ao menos 1 transação completada."""
        zero_days = daily_revenue_df[daily_revenue_df["transaction_count"] == 0]
        assert len(zero_days) == 0, f"{len(zero_days)} dias com zero transações"


# ─── Camada 4: Volume mínimo ──────────────────────────────────────────────────

class TestDataVolume:
    def test_minimum_order_volume(self, all_orders_df):
        """A tabela deve ter ao menos 100 pedidos após o seed."""
        assert len(all_orders_df) >= 100, (
            f"Apenas {len(all_orders_df)} pedidos — rode scripts/seed_db.py"
        )

    def test_minimum_user_volume(self, users_df):
        """Devem existir ao menos 50 usuários."""
        assert len(users_df) >= 50, (
            f"Apenas {len(users_df)} usuários — rode scripts/seed_db.py"
        )
