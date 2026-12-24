"""Recommandations : des produits achetés par des clients aux goûts proches."""

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


class Recommender:
    def __init__(self, sales: pd.DataFrame, min_customers: int = 20, shrinkage: float = 10) -> None:
        bought = sales[sales["quantity"] > 0].drop_duplicates(["customer", "product"])
        # Trop peu d'acheteurs : les ressemblances seraient dues au hasard.
        counts = bought["product"].value_counts()
        bought = bought[bought["product"].isin(counts.index[counts >= min_customers])]
        self.names = bought.drop_duplicates("product").set_index("product")["name"]
        customers, self.customers = pd.factorize(bought["customer"])
        products, self.products = pd.factorize(bought["product"])
        ones = np.ones(len(bought), dtype=np.float32)
        self.history = csr_matrix((ones, (customers, products)))

        together = (self.history.T @ self.history).toarray()
        self.popularity = together.diagonal().copy()
        size = np.sqrt(np.outer(self.popularity, self.popularity))
        self.similarity = together / (size + shrinkage)
        np.fill_diagonal(self.similarity, 0)

    def scores(self) -> np.ndarray:
        """Note de chaque produit pour chaque client, -inf s'il l'a déjà acheté."""
        scores = self.history @ self.similarity
        scores[self.history.nonzero()] = -np.inf
        return scores

    def recommend(self, customer: int, count: int = 5) -> pd.DataFrame:
        """Produits conseillés, chacun avec l'achat passé qui l'explique le mieux."""
        rows = np.flatnonzero(self.customers == customer)
        if not len(rows):
            return pd.DataFrame(columns=["product", "because"])
        owned = self.history[rows[0]].indices
        links = self.similarity[owned]
        scores = links.sum(axis=0)
        scores[owned] = -np.inf
        best = np.argsort(-scores)[:count]
        names = self.names.loc[self.products].to_numpy()
        return pd.DataFrame(
            {"product": names[best], "because": names[owned[links[:, best].argmax(axis=0)]]}
        )
