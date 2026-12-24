"""Indicateurs d'activité : mois, fidélité, rythme d'achat, passages entre segments."""

import numpy as np
import pandas as pd

from src.segments import SEGMENTS, segment_customers

LOOK_BACK_DAYS = 90
LATE = 2.0  # en retard : silence deux fois plus long que l'intervalle habituel
MIN_ORDERS = 3  # en dessous, on ne peut pas parler de rythme


def monthly(sales: pd.DataFrame) -> pd.DataFrame:
    """Ventes nettes, clients actifs, nouveaux clients et panier, par mois complet."""
    month = sales["date"].dt.to_period("M")
    bought = sales["quantity"] > 0
    groups = sales[bought].groupby(month[bought])
    first = month[bought].groupby(sales.loc[bought, "customer"]).min()
    table = pd.DataFrame(
        {
            "amount": sales.groupby(month)["amount"].sum(),
            "customers": groups["customer"].nunique(),
            "orders": groups["invoice"].nunique(),
            "new": first.value_counts(),
        }
    ).sort_index()
    table["basket"] = table["amount"] / table["orders"]
    # Le dernier mois s'arrête en cours de route : le comparer aux autres tromperait.
    last = sales["date"].max()
    return table if last.day == last.days_in_month else table.iloc[:-1]


def cohorts(sales: pd.DataFrame) -> pd.DataFrame:
    """Part des clients qui rachètent, par mois de première commande et mois écoulés."""
    months = monthly(sales).index
    bought = sales[sales["quantity"] > 0]
    month = bought["date"].dt.to_period("M")
    first = month.groupby(bought["customer"]).transform("min")
    frame = pd.DataFrame({"customer": bought["customer"], "month": month, "first": first})
    frame = frame[frame["month"] <= months[-1]]
    frame["age"] = [(m - f).n for m, f in zip(frame["month"], frame["first"], strict=True)]
    counts = frame.groupby(["first", "age"])["customer"].nunique().unstack()
    return counts.div(counts[0], axis=0).drop(columns=0).dropna(how="all")


def rhythm(sales: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    """Intervalle habituel entre deux commandes, et retard par rapport à ce rythme."""
    bought = sales[sales["quantity"] > 0]
    days = bought.assign(day=bought["date"].dt.normalize()).groupby("customer")["day"]
    span = (days.max() - days.min()).dt.days
    interval = span / (days.nunique() - 1).replace(0, np.nan)
    table = customers.assign(interval=interval, visits=days.nunique())
    table = table[table["visits"] >= MIN_ORDERS]
    return table.assign(delay=table["recency"] / table["interval"])


def late_customers(sales: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    """Clients réguliers dont le silence dépasse deux fois leur rythme, du plus gros au plus petit.

    Un mois de silence au minimum : une semaine de retard ne veut rien dire.
    """
    table = rhythm(sales, customers)
    late = table[(table["delay"] >= LATE) & (table["recency"] >= 30)]
    return late.sort_values("amount", ascending=False)


def moves(sales: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    """Où sont aujourd'hui les clients de chaque segment d'il y a 90 jours (nombre de clients)."""
    then = sales["date"].max().normalize() - pd.Timedelta(days=LOOK_BACK_DAYS)
    before = segment_customers(sales[sales["date"] < then], then)["segment"]
    now = customers["segment"].reindex(before.index)
    names = list(SEGMENTS)
    return pd.crosstab(before, now).reindex(index=names, columns=names, fill_value=0)


def favourite_products(
    sales: pd.DataFrame, customers: pd.DataFrame, segment: str, min_share: float = 0.05
) -> pd.DataFrame:
    """Produits d'un segment : part de ses clients qui l'achètent, et part chez les autres."""
    bought = sales[sales["quantity"] > 0].drop_duplicates(["customer", "product"])
    inside = bought["customer"].map(customers["segment"] == segment)
    bought, inside = bought[inside.notna()], inside.dropna().astype(bool)
    size = int((customers["segment"] == segment).sum())
    table = pd.DataFrame(
        {
            "share": bought[inside].groupby("name")["customer"].nunique() / size,
            "elsewhere": bought[~inside].groupby("name")["customer"].nunique()
            / (len(customers) - size),
        }
    ).fillna(0)
    table = table[table["share"] >= min_share]
    return table.assign(gap=table["share"] - table["elsewhere"])


def concentration(amounts: pd.Series, share: float = 0.5) -> int:
    """Combien de clients, ou de produits, suffisent pour faire cette part du total."""
    ordered = amounts.sort_values(ascending=False).cumsum()
    return int((ordered < share * amounts.sum()).sum()) + 1
