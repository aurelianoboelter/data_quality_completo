"""
create_expectations.py — Cria uma Expectation Suite do Great Expectations
conectada diretamente ao Postgres (sem CSV).

Este script usa a API do GE 0.18.x (Fluent API).
Execute depois de rodar 'great_expectations init' na raiz do projeto.

Execução:
    export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
    python scripts/create_expectations.py
"""

import os
import great_expectations as gx

DB_URL = os.environ.get(
    "DB_URL",
    "postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab",
)


def main():
    context = gx.get_context()

    # ─── 1. Datasource: conexão com Postgres via SQLAlchemy ───────────────────
    datasource = context.sources.add_or_update_sql(
        name="postgres_dq_lab",
        connection_string=DB_URL,
    )

    # ─── 2. Asset: tabela fct_orders ─────────────────────────────────────────
    asset = datasource.add_table_asset(
        name="fct_orders",
        table_name="fct_orders",
    )

    # ─── 3. Batch request: todos os dados da tabela ───────────────────────────
    batch_request = asset.build_batch_request()

    # ─── 4. Expectation Suite ─────────────────────────────────────────────────
    suite_name = "orders_quality_suite"
    context.add_or_update_expectation_suite(suite_name)
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name=suite_name,
    )

    # ─── 5. Expectations ──────────────────────────────────────────────────────

    # Nulos
    validator.expect_column_values_to_not_be_null("order_id")
    validator.expect_column_values_to_not_be_null("user_id")
    validator.expect_column_values_to_not_be_null("order_date")
    validator.expect_column_values_to_not_be_null("order_total")
    validator.expect_column_values_to_not_be_null("order_status")

    # Unicidade
    validator.expect_column_values_to_be_unique("order_id")

    # Valores válidos de status
    validator.expect_column_values_to_be_in_set(
        "order_status",
        value_set=["pending", "completed", "cancelled", "refunded"],
    )

    # Ranges numéricos
    validator.expect_column_values_to_be_between(
        "order_total",
        min_value=0.0,
        max_value=1_000_000.0,
    )

    # Volume mínimo de linhas
    validator.expect_table_row_count_to_be_between(
        min_value=100,
        max_value=None,
    )

    # Colunas esperadas (schema)
    validator.expect_table_columns_to_match_set(
        column_set=["order_id", "user_id", "order_date", "order_total", "order_status"],
        exact_match=False,  # permite colunas extras
    )

    # ─── 6. Salvar suite ──────────────────────────────────────────────────────
    validator.save_expectation_suite(discard_failed_expectations=False)
    print(f"Suite '{suite_name}' salva com sucesso.")

    # ─── 7. Checkpoint ────────────────────────────────────────────────────────
    checkpoint = context.add_or_update_checkpoint(
        name="orders_checkpoint",
        validations=[
            {
                "batch_request": batch_request,
                "expectation_suite_name": suite_name,
            }
        ],
    )
    print("Checkpoint 'orders_checkpoint' criado.")
    print()
    print("Para rodar o checkpoint:")
    print("  python -c \"")
    print("  import great_expectations as gx")
    print("  ctx = gx.get_context()")
    print("  result = ctx.run_checkpoint('orders_checkpoint')")
    print("  print(result['success'])\"")


if __name__ == "__main__":
    main()
