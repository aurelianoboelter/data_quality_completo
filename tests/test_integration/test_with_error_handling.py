"""
Testes que demonstram como capturar e inspecionar erros de qualidade.

Em vez de falhar abruptamente, estes testes coletam os erros (lazy validation)
e reportam TODOS os problemas encontrados de uma vez — útil para debugging.
"""

import pytest
import pandas as pd
import pandera as pa
from pandera.errors import SchemaErrors

from schemas.orders_schema import orders_schema


class TestOrdersWithLazyValidation:
    def test_collect_all_schema_errors(self, orders_df):
        """
        Com lazy=True, o Pandera não para no primeiro erro —
        ele coleta todas as violações e levanta SchemaErrors ao final.
        Isso é muito mais útil em produção do que falhar no primeiro problema.
        """
        try:
            orders_schema.validate(orders_df, lazy=True)
        except SchemaErrors as e:
            # Imprime um relatório legível de todos os erros encontrados
            failure_cases = e.failure_cases
            pytest.fail(
                f"\n{'='*60}\n"
                f"Schema violations encontradas ({len(failure_cases)} erros):\n"
                f"{failure_cases[['schema_context', 'column', 'check', 'failure_case']].to_string()}\n"
                f"{'='*60}"
            )

    def test_total_matches_items_sum(self, all_orders_df, order_items_df):
        """
        Verifica se order_total bate com a soma dos itens.
        O seed insere ~3% de pedidos com total errado intencionalmente.
        """
        item_totals = (
            order_items_df.groupby("order_id")["item_total"]
            .sum()
            .reset_index()
            .rename(columns={"item_total": "computed_total"})
        )

        merged = all_orders_df.merge(item_totals, on="order_id", how="inner")
        merged["diff"] = (merged["order_total"] - merged["computed_total"]).abs()

        # Tolerância de R$ 0,01 para arredondamento de float
        mismatched = merged[merged["diff"] > 0.01]

        if len(mismatched) > 0:
            pct = len(mismatched) / len(merged) * 100
            pytest.fail(
                f"\n{len(mismatched)} pedidos ({pct:.1f}%) com total diferente da soma dos itens:\n"
                f"{mismatched[['order_id', 'order_total', 'computed_total', 'diff']].head(10).to_string()}"
            )
