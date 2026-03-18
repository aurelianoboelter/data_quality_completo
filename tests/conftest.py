"""
conftest.py — fixtures compartilhadas entre todos os testes.

O pytest carrega este arquivo automaticamente antes de qualquer teste.
Fixtures com scope="session" são criadas uma vez por execução do pytest
(ao contrário de scope="function", que é o padrão e cria uma por teste).
"""

import os
import pytest
import pandas as pd
import sqlalchemy as sa


# ─── Fixtures de banco ────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def db_engine():
    """
    Cria o engine SQLAlchemy uma única vez por sessão de testes.
    Se DB_URL não estiver definido, pula todos os testes que dependem deste fixture.

    Para definir antes de rodar:
        export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
    """
    db_url = os.environ.get("DB_URL")
    if not db_url:
        pytest.skip("DB_URL não definido — pule os testes de integração ou exporte a variável")
    return sa.create_engine(db_url)


@pytest.fixture(scope="session")
def db_connection(db_engine):
    """
    Conexão ativa durante toda a sessão de testes.
    O 'with ... as conn' garante que a conexão seja fechada ao final.
    """
    with db_engine.connect() as conn:
        yield conn


# ─── Fixtures de DataFrames (leitura do banco) ────────────────────────────────

@pytest.fixture
def orders_df(db_connection):
    """Pedidos dos últimos 7 dias para testes de qualidade."""
    query = """
        SELECT order_id, user_id, order_date, order_total, order_status
        FROM fct_orders
        WHERE order_date >= NOW() - INTERVAL '7 days'
    """
    return pd.read_sql(query, db_connection)


@pytest.fixture
def all_orders_df(db_connection):
    """Todos os pedidos (para testes de volume e integridade)."""
    return pd.read_sql(
        "SELECT order_id, user_id, order_date, order_total, order_status FROM fct_orders",
        db_connection,
    )


@pytest.fixture
def users_df(db_connection):
    """Todos os usuários (para checar integridade referencial)."""
    return pd.read_sql("SELECT user_id FROM stg_users", db_connection)


@pytest.fixture
def daily_revenue_df(db_connection):
    """Receita diária agregada (apenas pedidos 'completed')."""
    query = """
        SELECT
            order_date::date AS date,
            SUM(order_total)  AS daily_revenue,
            COUNT(*)          AS transaction_count
        FROM fct_orders
        WHERE order_status = 'completed'
        GROUP BY order_date::date
        ORDER BY date
    """
    return pd.read_sql(query, db_connection)


@pytest.fixture
def order_items_df(db_connection):
    """Itens de pedido (para checar se total bate com a soma dos itens)."""
    return pd.read_sql(
        "SELECT order_id, item_price, quantity, item_total FROM fct_order_items",
        db_connection,
    )
