"""Segments de clients selon la récence, la fréquence et le montant de leurs achats."""

from dataclasses import dataclass

import pandas as pd

LEVELS = 5


@dataclass(frozen=True)
class Segment:
    meaning: str
    action: str


SEGMENTS = {
    "Champions": Segment(
        "Achètent souvent, beaucoup, et sont venus récemment.",
        "Les remercier et leur montrer les nouveautés en premier.",
    ),
    "Réguliers": Segment(
        "Clients actifs, de valeur moyenne ou bonne.",
        "Leur recommander des produits proches de leurs achats.",
    ),
    "Petits acheteurs récents": Segment(
        "Venus récemment, avec peu de commandes.",
        "Les inviter à une deuxième ou troisième commande.",
    ),
    "À ne pas perdre": Segment(
        "Gros clients qui ne sont pas revenus depuis longtemps.",
        "Les appeler avant tous les autres.",
    ),
    "En sommeil": Segment(
        "Peu d'achats, et plus rien depuis longtemps.",
        "Une relance par e-mail suffit : le gain attendu est faible.",
    ),
}


def score(values: pd.Series) -> pd.Series:
    """Note de 1 à 5 : 5 pour les 20 % de clients les plus hauts."""
    return pd.qcut(values.rank(method="first"), LEVELS, labels=False) + 1


def name_segment(recency: int, value: float) -> str:
    """`recency` et `value` sont des notes de 1 à 5, 5 étant la meilleure."""
    if recency <= 2:
        return "À ne pas perdre" if value >= 4 else "En sommeil"
    if recency >= 4 and value >= 4:
        return "Champions"
    return "Réguliers" if value >= 3 else "Petits acheteurs récents"


def segment_customers(sales: pd.DataFrame, today: pd.Timestamp | None = None) -> pd.DataFrame:
    """Récence (jours), fréquence (commandes), montant net et segment de chaque client."""
    today = today or sales["date"].max()
    purchases = sales[sales["quantity"] > 0].groupby("customer")
    customers = pd.DataFrame(
        {
            "recency": (today - purchases["date"].max()).dt.days,
            "orders": purchases["invoice"].nunique(),
            "amount": sales.groupby("customer")["amount"].sum(),
        }
    ).dropna()
    # Montant négatif : retours d'achats faits avant le début des données.
    customers = customers[customers["amount"] > 0].astype({"recency": int, "orders": int})
    recency = score(-customers["recency"])
    value = (score(customers["orders"]) + score(customers["amount"])) / 2
    customers["segment"] = [name_segment(r, v) for r, v in zip(recency, value, strict=True)]
    return customers


def summarize(customers: pd.DataFrame) -> pd.DataFrame:
    """Taille et poids de chaque segment, dans l'ordre de SEGMENTS."""
    table = customers.groupby("segment").agg(
        customers=("amount", "size"),
        amount=("amount", "sum"),
        median_amount=("amount", "median"),
        median_orders=("orders", "median"),
        median_recency=("recency", "median"),
    )
    table["customer_share"] = table["customers"] / table["customers"].sum()
    table["amount_share"] = table["amount"] / table["amount"].sum()
    return table.reindex(list(SEGMENTS)).dropna()
