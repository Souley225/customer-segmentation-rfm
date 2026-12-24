"""Interface Streamlit : streamlit run app.py"""

import json
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.data import SALES
from src.evaluate import RESULTS
from src.recommend import Recommender
from src.segments import SEGMENTS, segment_customers, summarize

INK, MUTED, ACCENT = "#111111", "#6B6B6B", "#2F6DB5"
PRIORITY = "À ne pas perdre"
MONEY = st.column_config.NumberColumn("Achats", format="%d £")


@st.cache_data
def load_sales() -> pd.DataFrame:
    return pd.read_parquet(SALES)


@st.cache_data
def load_customers() -> pd.DataFrame:
    return segment_customers(load_sales())


@st.cache_resource
def load_recommender() -> Recommender:
    return Recommender(load_sales())


@st.cache_data
def load_results() -> dict[str, Any]:
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def number(value: float) -> str:
    return f"{value:,.0f}".replace(",", "\u202f")


def pounds(value: float) -> str:
    return f"{number(value)} £"


def percent(value: float) -> str:
    return f"{100 * value:.0f} %"


def show(fig: go.Figure, height: int) -> None:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 10, "t": 10, "b": 0},
        font={"size": 14, "color": INK},
        dragmode=False,
        bargap=0.35,
        bargroupgap=0.05,
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
    )
    fig.update_xaxes(showticklabels=False, showgrid=False, zeroline=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def bars(values: pd.Series, texts: list[str], name: str, color: str) -> go.Bar:
    return go.Bar(
        x=values,
        y=values.index,
        orientation="h",
        name=name,
        text=texts,
        textposition="outside",
        cliponaxis=False,
        marker={"color": color, "cornerradius": 4},
        hovertemplate="%{y} : %{text}<extra></extra>",
    )


def render_overview() -> None:
    sales, customers = load_sales(), load_customers()
    table = summarize(customers)
    amounts = customers["amount"].sort_values(ascending=False)
    top_share = amounts.head(len(amounts) // 5).sum() / amounts.sum()

    left, middle, right = st.columns(3)
    left.metric("Clients", number(len(customers)))
    middle.metric("Achats, retours déduits", pounds(customers["amount"].sum()))
    right.metric("Commandes", number(sales.loc[sales["quantity"] > 0, "invoice"].nunique()))

    st.subheader("Qui fait le chiffre d'affaires ?")
    st.write(f"Les 20 % de clients qui dépensent le plus font **{percent(top_share)}** des achats.")
    fig = go.Figure()
    for column, name, color in (
        ("customer_share", "Part des clients", MUTED),
        ("amount_share", "Part des achats", ACCENT),
    ):
        fig.add_trace(bars(table[column], [percent(v) for v in table[column]], name, color))
    fig.update_xaxes(range=[0, table[["customer_share", "amount_share"]].max().max() * 1.12])
    show(fig, 420)

    st.subheader("Que faire avec chaque segment ?")
    for name in table.index:
        st.markdown(f"**{name}.** {SEGMENTS[name].meaning} {SEGMENTS[name].action}")


def render_segment() -> None:
    sales, customers = load_sales(), load_customers()
    table = summarize(customers)
    name = st.selectbox("Segment", list(table.index))
    segment = table.loc[name]
    st.write(f"{SEGMENTS[name].meaning} {SEGMENTS[name].action}")

    left, middle, right = st.columns(3)
    left.metric("Clients", number(segment["customers"]))
    middle.metric("Part des achats", percent(segment["amount_share"]))
    right.metric("Achats d'un client typique", pounds(segment["median_amount"]))

    st.subheader("Comparé aux autres segments")
    measures = {
        "Dernière commande (jours)": ("median_recency", number),
        "Nombre de commandes": ("median_orders", number),
        "Achats": ("median_amount", pounds),
    }
    measure = st.radio("Client médian de chaque segment", list(measures), horizontal=True)
    column, write = measures[measure]
    fig = go.Figure(bars(table[column], [write(v) for v in table[column]], measure, ACCENT))
    fig.update_traces(marker_color=[ACCENT if other == name else MUTED for other in table.index])
    fig.update_xaxes(range=[0, table[column].max() * 1.2])
    show(fig, 280)

    st.subheader("Leurs produits préférés")
    members = customers.index[customers["segment"] == name]
    bought = sales[sales["customer"].isin(members) & (sales["quantity"] > 0)]
    products = bought.groupby("name").agg(
        customers=("customer", "nunique"), amount=("amount", "sum")
    )
    products["share"] = 100 * products.pop("customers") / len(members)
    st.dataframe(
        products.nlargest(10, "share").reset_index()[["name", "share", "amount"]],
        hide_index=True,
        width="stretch",
        column_config={
            "name": "Produit",
            "share": st.column_config.ProgressColumn(
                "Clients qui l'ont acheté", format="%.0f %%", min_value=0, max_value=100
            ),
            "amount": MONEY,
        },
    )


def render_priorities() -> None:
    customers = load_customers()
    lost = customers[customers["segment"] == PRIORITY].sort_values("amount", ascending=False)
    st.write(
        f"**{len(lost)} gros clients** ne sont pas revenus depuis longtemps. Ils ont acheté pour "
        f"{pounds(lost['amount'].sum())} au total. Commencez par le haut de la liste."
    )
    table = lost.reset_index()[["customer", "amount", "orders", "recency"]]
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "customer": st.column_config.NumberColumn("Client", format="%d"),
            "amount": MONEY,
            "orders": "Commandes",
            "recency": st.column_config.NumberColumn("Dernière commande", format="%d jours"),
        },
    )
    st.download_button(
        "Télécharger la liste",
        table.to_csv(index=False).encode("utf-8-sig"),
        "clients_a_relancer.csv",
        "text/csv",
    )


def render_customer() -> None:
    sales, customers = load_sales(), load_customers()
    ranked = customers.sort_values("amount", ascending=False)
    customer = st.selectbox("Client (du plus gros au plus petit)", ranked.index)
    profile = customers.loc[customer]
    left, middle, right = st.columns(3)
    left.metric("Achats", pounds(profile["amount"]))
    middle.metric("Commandes", number(profile["orders"]))
    right.metric("Dernière commande", f"{profile['recency']} jours")
    st.write(f"**{profile['segment']}.** {SEGMENTS[profile['segment']].action}")

    with st.container(border=True):
        st.subheader("À lui recommander")
        products = load_recommender().recommend(customer)
        if products.empty:
            st.write("Pas assez d'achats pour une recommandation.")
        else:
            products.columns = ["Produit conseillé", "Parce qu'il a acheté"]
            st.dataframe(products, hide_index=True, width="stretch")

    with st.container(border=True):
        st.subheader("Ses derniers achats")
        history = sales[sales["customer"] == customer].sort_values("date", ascending=False)
        st.dataframe(
            history.head(10)[["date", "name", "quantity", "amount"]],
            hide_index=True,
            width="stretch",
            column_config={
                "date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
                "name": "Produit",
                "quantity": "Quantité",
                "amount": st.column_config.NumberColumn("Montant", format="%.2f £"),
            },
        )


def render_reliability() -> None:
    results = load_results()
    st.write(
        f"Test : on s'arrête au {pd.Timestamp(results['cutoff']):%d/%m/%Y}, on calcule les "
        "segments et les recommandations, puis on regarde ce que les clients ont vraiment fait "
        "pendant les 90 jours suivants."
    )
    st.subheader("Les segments annoncent-ils la suite ?")
    segments = pd.DataFrame(results["segments"]).set_index("segment")
    for title, column, write in (
        ("Clients revenus dans les 90 jours", "returned", percent),
        ("Dépense moyenne par client ensuite", "spent", pounds),
    ):
        st.markdown(f"**{title}**")
        fig = go.Figure(bars(segments[column], [write(v) for v in segments[column]], title, ACCENT))
        fig.update_xaxes(range=[0, segments[column].max() * 1.2])
        show(fig, 260)

    st.subheader("Les recommandations visent-elles juste ?")
    scores = results["recommendations"]
    st.write(
        f"Parmi {number(scores['customers'])} clients revenus, part de ceux qui ont acheté au "
        "moins un des 10 produits conseillés, sans compter ceux qu'ils connaissaient déjà."
    )
    rates = pd.Series(
        {
            "Clients aux goûts proches": scores["similar_customers"],
            "Meilleures ventes": scores["best_sellers"],
        }
    )
    fig = go.Figure(bars(rates, [percent(v) for v in rates], "Réussite", ACCENT))
    fig.update_traces(marker_color=[ACCENT, MUTED])
    fig.update_xaxes(range=[0, rates.max() * 1.2])
    show(fig, 150)


def main() -> None:
    st.set_page_config(page_title="Segmentation client", page_icon="🛍️", layout="centered")
    st.title("Connaître ses clients")
    st.caption("Un grossiste en cadeaux au Royaume-Uni, décembre 2010 à décembre 2011")
    pages = {
        "Vue d'ensemble": render_overview,
        "Segments": render_segment,
        "À relancer": render_priorities,
        "Un client": render_customer,
        "Fiabilité": render_reliability,
    }
    for tab, render in zip(st.tabs(list(pages)), pages.values(), strict=True):
        with tab:
            render()


main()
