# Segmentation client et recommandation de produits

Un grossiste en cadeaux a 4 320 clients, et 22 % d'entre eux font 67 % de ses ventes. Ce projet répond à trois questions : qui sont ces clients, lesquels sont en train de partir, et que proposer à chacun.

**[Tester la démo](https://customer-segmentation-project-591h.onrender.com/)** (le premier chargement peut prendre une minute si l'application est en veille ; [adresse de secours](https://segmentation-client.streamlit.app/))

## Ce que montre l'application

| Page | Question |
| --- | --- |
| Vue d'ensemble | Qui fait les ventes, et que faire avec chaque segment ? |
| À relancer | Quels clients réguliers sont en retard sur leur propre rythme d'achat ? |
| Segments | Que devient un segment trois mois plus tard, et qu'achète-t-il de particulier ? |
| Activité | Quand vend-on, à combien de clients, et combien reviennent ? |
| Un client | Quand commande-t-il, et que lui proposer ? |
| Fiabilité | Les segments et les conseils se vérifient-ils ensuite ? |

Les listes de clients se téléchargent en CSV.

## Résultats

Test : on arrête les données au 10 septembre 2011, on calcule les segments, puis on regarde ce que les clients ont fait pendant les 90 jours suivants.

| Segment | Clients | Revenus dans les 90 jours | Dépense moyenne ensuite |
| --- | --- | --- | --- |
| Champions | 784 | 86 % | 2 158 £ |
| Réguliers | 655 | 66 % | 542 £ |
| Petits acheteurs récents | 577 | 47 % | 333 £ |
| À ne pas perdre | 123 | 65 % | 647 £ |
| En sommeil | 1 221 | 37 % | 203 £ |

Les clients « à ne pas perdre » dépensent ensuite trois fois plus que les clients « en sommeil », alors que les deux groupes sont absents depuis longtemps. Les relancer en premier a donc du sens.

Pour les recommandations, 45 % des clients revenus ont acheté au moins un des 10 produits conseillés, contre 33 % si on conseille simplement les meilleures ventes. Seuls comptent les produits qu'ils n'avaient jamais achetés.

## Méthode

1. **Nettoyage.** Les commandes annulées sont retirées avec leur annulation. Sans cela, le produit le plus vendu serait une commande de 168 470 £ annulée douze minutes plus tard, et son acheteur serait classé parmi les meilleurs clients. Les frais de port et les remises ne sont pas comptés comme des produits.
2. **Segments.** Chaque client reçoit une note de 1 à 5 pour sa récence, sa fréquence et son montant d'achats (méthode RFM). Cinq règles simples, dans `src/segments.py`, donnent un segment à tous les clients.
3. **Recommandations.** Deux produits se ressemblent s'ils sont achetés par les mêmes clients. On conseille les produits les plus proches de l'historique du client, avec l'achat qui explique chaque conseil.

### Limites

- Une seule année de données : on ne sépare pas un client perdu d'un client qui n'achète que pour Noël.
- Beaucoup de clients sont des revendeurs. Leurs habitudes ne ressemblent pas à celles de particuliers.

## Lancer le projet

Python 3.11 ou plus. Les ventes nettoyées sont dans le dépôt, l'application démarre donc directement :

```bash
pip install -r requirements.txt
streamlit run app.py
```

Pour tout recalculer :

```bash
pip install -r requirements-dev.txt
python -m src.data        # télécharge et nettoie les ventes (environ 2 minutes)
python -m src.evaluate    # refait le test sur 90 jours
pytest
```

| Fichier | Rôle |
| --- | --- |
| `app.py` | interface Streamlit |
| `src/data.py` | téléchargement et nettoyage |
| `src/segments.py` | notes et règles des segments |
| `src/analytics.py` | mois, fidélité, rythme d'achat, passages entre segments |
| `src/recommend.py` | recommandations |
| `src/evaluate.py` | test sur les 90 jours suivants |

## Données et licence

Chen, D. (2015), [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), UCI Machine Learning Repository, licence CC BY 4.0. Le fichier `data/sales.parquet` en est une version nettoyée. Le code est sous licence [MIT](LICENSE).
