"""
Utilitaires partagés entre les modules.
"""
import pandas as pd
import yaml

def load_config():
    with open('config/config.yaml', 'r') as file:
        return yaml.safe_load(file)

def format_currency(value):
    return f"£{value:,.2f}"

def safe_qcut(series, q, labels):
    """pd.qcut échoue si les valeurs sont trop groupées; duplicates='drop' évite ça."""
    try:
        return pd.qcut(series, q, labels=labels, duplicates='drop')
    except ValueError:
        return pd.Series([labels[0]] * len(series))