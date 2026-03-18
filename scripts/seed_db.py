"""
seed_db.py — Popula o banco com dados de exemplo para o laboratório.

Execução:
    export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
    python scripts/seed_db.py

O script cria três tabelas:
    - stg_users        : 50 usuários (user_id 1-50)
    - fct_orders       : pedidos dos últimos 40 dias, com ~3% de totais errados
    - fct_order_items  : itens de cada pedido

Anomalias intencionais (para treinar a detecção):
    - Alguns pedidos têm user_id 51-55 (sem usuário → viola integridade referencial)
    - ~3% dos pedidos têm order_total diferente da soma dos itens
"""

import os
import random
from datetime import datetime, timedelta

import pandas as pd
import sqlalchemy as sa

DB_URL = os.environ.get("DB_URL")
if not DB_URL:
    raise SystemExit(
        "Erro: variável de ambiente DB_URL não definida.\n"
        "Execute: export DB_URL='postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab'"
    )

random.seed(42)  # Semente fixa para reprodutibilidade


def seed_users() -> pd.DataFrame:
    """Cria 50 usuários com emails únicos."""
    now = datetime.now()
    return pd.DataFrame({
        "user_id": list(range(1, 51)),
        "email": [f"user{i}@example.com" for i in range(1, 51)],
        "created_at": [now - timedelta(days=random.randint(1, 365)) for _ in range(50)],
    })


def seed_orders_and_items() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Cria pedidos dos últimos 40 dias com itens associados.

    Anomalias intencionais:
    - user_id 51-55: usuários que não existem em stg_users
    - ~3% dos pedidos: order_total não bate com a soma dos itens
    """
    now = datetime.now()
    orders = []
    items = []
    order_id = 1

    for day in range(0, 40):
        order_date = (now - timedelta(days=day)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        # Entre 30 e 120 pedidos por dia
        for _ in range(random.randint(30, 120)):
            # Inclui user_ids 51-55 (inválidos) para testar integridade referencial
            uid = random.randint(1, 55)
            status = random.choice(["pending", "completed", "cancelled", "refunded"])
            n_items = random.randint(1, 5)

            item_total_sum = 0.0
            for _ in range(n_items):
                price = round(random.uniform(5.0, 300.0), 2)
                qty = random.randint(1, 3)
                line_total = round(price * qty, 2)
                item_total_sum += line_total
                items.append({
                    "order_id": order_id,
                    "item_price": price,
                    "quantity": qty,
                    "item_total": line_total,
                })

            # ~3% de chance de total errado (bug proposital)
            stored_total = item_total_sum
            if random.random() < 0.03:
                stored_total = round(item_total_sum + random.uniform(5, 20), 2)

            orders.append({
                "order_id": order_id,
                "user_id": uid,
                "order_date": order_date,
                "order_total": float(round(stored_total, 2)),
                "order_status": status,
            })
            order_id += 1

    return pd.DataFrame(orders), pd.DataFrame(items)


def main():
    engine = sa.create_engine(DB_URL)

    users_df = seed_users()
    orders_df, items_df = seed_orders_and_items()

    with engine.begin() as conn:
        users_df.to_sql("stg_users", conn, if_exists="replace", index=False)
        orders_df.to_sql("fct_orders", conn, if_exists="replace", index=False)
        items_df.to_sql("fct_order_items", conn, if_exists="replace", index=False)

    print(f"OK: {len(users_df)} usuários inseridos em stg_users")
    print(f"OK: {len(orders_df)} pedidos inseridos em fct_orders")
    print(f"OK: {len(items_df)} itens inseridos em fct_order_items")
    print()

    # Estatísticas das anomalias inseridas
    invalid_users = orders_df[orders_df["user_id"] > 50]
    print(f"Anomalias inseridas para treino:")
    print(f"  - {len(invalid_users)} pedidos com user_id inválido (51-55)")

    # Detecta os totais errados via cálculo no DataFrame
    item_totals = items_df.groupby("order_id")["item_total"].sum().reset_index()
    item_totals.columns = ["order_id", "computed_total"]
    merged = orders_df.merge(item_totals, on="order_id")
    mismatched = merged[abs(merged["order_total"] - merged["computed_total"]) > 0.01]
    pct = len(mismatched) / len(orders_df) * 100
    print(f"  - {len(mismatched)} pedidos com total errado ({pct:.1f}%)")


if __name__ == "__main__":
    main()
