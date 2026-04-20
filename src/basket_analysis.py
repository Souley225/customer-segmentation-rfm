"""
Analyse des associations de produits par panier (algorithme Apriori).
"""
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from src.utils import load_config

def perform_basket_analysis(df):
    """Extrait les règles d'association produit/produit."""
    config = load_config()

    # Limiter à un sous-ensemble pour ne pas saturer la mémoire
    top_invoices = df['InvoiceNo'].value_counts().head(1000).index
    top_products = df['Description'].value_counts().head(500).index

    df_sample = df[df['InvoiceNo'].isin(top_invoices) &
                   df['Description'].isin(top_products)]

    basket = (df_sample.groupby(['InvoiceNo', 'Description'])['Quantity']
              .sum().unstack().fillna(0)
              .map(lambda x: 1 if x > 0 else 0))

    if basket.shape[1] > 200:
        basket = basket.loc[:, basket.sum() > 10]

    frequent_itemsets = apriori(basket,
                              min_support=0.05,
                              use_colnames=True,
                              low_memory=True)

    if frequent_itemsets.empty:
        return pd.DataFrame()

    rules = association_rules(frequent_itemsets, metric='lift',
                            min_threshold=1.2)

    rules = rules[rules['confidence'] >= 0.3]
    return rules.head(50)