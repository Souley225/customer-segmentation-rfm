"""
Recommandations produits par règles d'association et popularité segment.
"""
import pandas as pd
from src.utils import load_config

def get_customer_recommendations(df, rfm, rules, customer_id):
    """
    Retourne jusqu'à 10 recommandations pour un client.
    Priorité aux règles d'association (avec lift); complété par les top produits du segment.
    """
    config = load_config()

    history = df[df['CustomerID'] == customer_id]['Description'].unique()
    recommendations_with_lift = []

    # Recommandations par règles d'association
    if not rules.empty:
        for _, rule in rules.iterrows():
            if set(rule['antecedents']).issubset(history):
                for cons in rule['consequents']:
                    if cons not in history:
                        recommendations_with_lift.append({
                            'produit': cons,
                            'lift': round(rule['lift'], 2),
                            'confidence': round(rule['confidence'], 2),
                            'source': 'Association'
                        })

    # Compléter avec les top produits du même segment
    segment = rfm.loc[customer_id, 'Segment']
    segment_customers = rfm[rfm['Segment'] == segment].index
    segment_sales = (df[df['CustomerID'].isin(segment_customers)]
                    .groupby('Description')['TotalPrice'].sum()
                    .sort_values(ascending=False))

    for product in segment_sales.head(config['recommendations']['top_n_segment']).index:
        if product not in history:
            if not any(r['produit'] == product for r in recommendations_with_lift):
                recommendations_with_lift.append({
                    'produit': product,
                    'lift': None,
                    'confidence': None,
                    'source': 'Segment'
                })

    # lift None = recommandation segment, placée en dernier
    recommendations_with_lift.sort(
        key=lambda x: (x['lift'] is None, -x['lift'] if x['lift'] else 0),
        reverse=False
    )

    return {
        'history': list(history),
        'recommendations': recommendations_with_lift[:10]
    }