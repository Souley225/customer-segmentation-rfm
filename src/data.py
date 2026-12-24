"""Ventes : téléchargement et nettoyage."""

from pathlib import Path

import pandas as pd

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx"
SALES = Path("data/sales.parquet")


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par produit et par facture ; les retours ont un montant négatif."""
    sales = raw.dropna(subset=["CustomerID"]).drop_duplicates()
    sales = sales[sales["UnitPrice"] > 0].rename(
        columns={
            "InvoiceNo": "invoice",
            "StockCode": "product",
            "Description": "name",
            "Quantity": "quantity",
            "InvoiceDate": "date",
            "CustomerID": "customer",
        }
    )
    sales["customer"] = sales["customer"].astype(int)
    sales["amount"] = sales["quantity"] * sales["UnitPrice"]
    # Les vrais produits ont un code à 5 chiffres. Le reste : port, remises, frais bancaires.
    sales = sales[sales["product"].str.match(r"\d{5}")]
    # Un produit garde un seul nom, le plus fréquent.
    names = sales.groupby("product")["name"].agg(lambda n: n.mode().iloc[0]).str.strip()
    sales["name"] = sales["product"].map(names)
    columns = ["invoice", "customer", "date", "product", "name", "quantity", "amount"]
    return drop_cancelled(sales[columns]).sort_values("date", ignore_index=True)


def drop_cancelled(sales: pd.DataFrame) -> pd.DataFrame:
    """Retire les achats annulés en entier, avec l'annulation correspondante."""
    # Le n-ième achat d'une quantité donnée est associé au n-ième retour de cette quantité.
    lines = sales.sort_values("date").assign(
        size=lambda s: s["quantity"].abs(), returned=lambda s: s["quantity"] < 0
    )
    key = ["customer", "product", "size"]
    lines["rank"] = lines.groupby([*key, "returned"]).cumcount()
    both = lines.groupby([*key, "rank"])["returned"].transform("nunique") == 2
    return sales.loc[lines.index[~both]]


if __name__ == "__main__":
    codes = {"InvoiceNo": str, "StockCode": str, "Description": str}
    SALES.parent.mkdir(exist_ok=True)
    clean(pd.read_excel(URL, dtype=codes)).to_parquet(SALES, index=False)
