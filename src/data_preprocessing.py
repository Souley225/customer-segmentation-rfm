"""
Chargement et nettoyage des données de vente.
"""
import pandas as pd
import yaml
from datetime import datetime
import requests

from src.utils import load_config

def load_and_clean_data(source_url=None):
    """Charge le fichier Excel, filtre les lignes invalides et calcule TotalPrice."""
    config = load_config()

    if source_url is None:
        source_url = config['data']['source_url']

    df = pd.read_excel(source_url)

    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])
    df['CustomerID'] = df['CustomerID'].astype('Int64')

    if config['data']['drop_na_customer']:
        df = df.dropna(subset=['CustomerID'])

    df = df[df['Quantity'] > config['data']['min_quantity']]
    df = df[df['UnitPrice'] > 0]
    df = df.drop_duplicates()

    df['TotalPrice'] = df['Quantity'] * df['UnitPrice']
    df['InvoiceMonth'] = df['InvoiceDate'].dt.to_period('M')

    return df