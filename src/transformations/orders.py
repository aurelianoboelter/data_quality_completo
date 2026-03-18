"""
Transformações de negócio para a tabela de pedidos.

Estas funções são testadas unitariamente (sem banco) no Módulo 1
e integradas com dados reais no Módulo 2.
"""

import pandas as pd
from typing import Literal

VALID_STATUSES = {"pending", "completed", "cancelled", "refunded"}


def normalize_order_status(df: pd.DataFrame) -> pd.DataFrame:
    """
    Padroniza order_status para minúsculas e substitui valores
    inválidos por NaN para facilitar a detecção posterior.
    """
    df = df.copy()
    df["order_status"] = df["order_status"].str.lower().str.strip()
    df.loc[~df["order_status"].isin(VALID_STATUSES), "order_status"] = None
    return df


def filter_orders_by_status(
    df: pd.DataFrame,
    status: Literal["pending", "completed", "cancelled", "refunded"],
) -> pd.DataFrame:
    """Retorna somente pedidos com o status especificado."""
    return df[df["order_status"] == status].copy()


def calculate_order_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega pedidos por dia e status.
    Retorna: order_date (date), order_status, order_count, total_revenue.
    """
    df = df.copy()
    # Garante que order_date é datetime antes de extrair só a data
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["order_day"] = df["order_date"].dt.date

    summary = (
        df.groupby(["order_day", "order_status"], dropna=False)
        .agg(
            order_count=("order_id", "count"),
            total_revenue=("order_total", "sum"),
        )
        .reset_index()
    )
    return summary


def flag_suspicious_orders(df: pd.DataFrame, threshold: float = 10_000.0) -> pd.DataFrame:
    """
    Adiciona coluna booleana 'is_suspicious' para pedidos com
    order_total acima do threshold (valor padrão: R$ 10.000).
    """
    df = df.copy()
    df["is_suspicious"] = df["order_total"] > threshold
    return df
