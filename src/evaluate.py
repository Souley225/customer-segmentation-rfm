"""Vérifie segments et recommandations sur les 90 jours suivants, inconnus du calcul."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data import SALES
from src.recommend import Recommender
from src.segments import SEGMENTS, segment_customers

RESULTS = Path("reports/results.json")
TEST_DAYS = 90
TOP = 10


def check_segments(past: pd.DataFrame, future: pd.DataFrame, today: pd.Timestamp) -> list[dict]:
    """Part des clients revenus et dépense moyenne ensuite, par segment."""
    customers = segment_customers(past, today)
    spent = future.groupby("customer")["amount"].sum().reindex(customers.index).fillna(0)
    returned = customers.index.isin(future.loc[future["quantity"] > 0, "customer"])
    table = customers.assign(spent=spent, returned=returned).groupby("segment")
    result = table.agg(
        customers=("amount", "size"), returned=("returned", "mean"), spent=("spent", "mean")
    )
    return result.reindex(list(SEGMENTS)).round(3).reset_index().to_dict("records")


def check_recommendations(past: pd.DataFrame, future: pd.DataFrame) -> dict[str, float]:
    """Part des clients revenus qui ont acheté au moins un des 10 produits conseillés.

    Seuls comptent les produits qu'ils n'avaient jamais achetés.
    """
    model = Recommender(past)
    bought = future[future["quantity"] > 0]
    rows = pd.Index(model.customers).get_indexer(bought["customer"])
    columns = pd.Index(model.products).get_indexer(bought["product"])
    known = (rows >= 0) & (columns >= 0)
    truth = np.zeros(model.history.shape, dtype=bool)
    truth[rows[known], columns[known]] = True
    owned = model.history.toarray() > 0
    truth &= ~owned
    active = truth.any(axis=1)

    popular = np.where(owned, -np.inf, model.popularity)
    result: dict[str, float] = {"customers": int(active.sum())}
    for name, scores in (("similar_customers", model.scores()), ("best_sellers", popular)):
        best = np.argsort(-scores[active], axis=1)[:, :TOP]
        result[name] = round(float(np.take_along_axis(truth[active], best, 1).any(1).mean()), 3)
    return result


def main() -> None:
    sales = pd.read_parquet(SALES)
    today = sales["date"].max().normalize() - pd.Timedelta(days=TEST_DAYS)
    past, future = sales[sales["date"] < today], sales[sales["date"] >= today]
    results = {
        "cutoff": f"{today:%Y-%m-%d}",
        "segments": check_segments(past, future, today),
        "recommendations": check_recommendations(past, future),
    }
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
