"""Interface Streamlit : streamlit run app.py"""

import html
import json
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics import (
    cohorts,
    concentration,
    favourite_products,
    late_customers,
    monthly,
    moves,
    rhythm,
)
from src.data import SALES
from src.evaluate import RESULTS
from src.recommend import Recommender
from src.segments import SEGMENTS, segment_customers, summarize

INK, MUTED, RULE = "#17231C", "#5F6B62", "#D9DFD3"
GREEN, BERRY = "#12613F", "#C2365A"
# Une couleur par segment, la même sur toutes les pages.
COLORS = {
    "Champions": "#12613F",
    "Réguliers": "#6FAE7F",
    "Petits acheteurs récents": "#E2AE2B",
    "À ne pas perdre": BERRY,
    "En sommeil": "#A9B0A8",
}
MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin"]
MONTHS += ["juil.", "août", "sept.", "oct.", "nov.", "déc."]

STYLE = f"""<style>
.block-container {{max-width:1120px; padding-top:3.2rem}}
h1 {{font-size:clamp(2rem,4.8vw,3.2rem)!important; font-weight:900!important;
  letter-spacing:-.03em; line-height:1.05!important}}
h2 {{font-size:1.5rem!important; padding-top:2.2rem!important}}
.facts {{display:flex; flex-wrap:wrap; gap:.8rem 3rem; border-top:6px solid {INK};
  padding-top:.8rem}}
.facts b {{font:900 1.7rem/1.15 'Red Hat Display',sans-serif; display:block}}
.facts span {{color:{MUTED}; font-size:.95rem; display:block; max-width:14rem}}
.catalogue {{border-bottom:1px solid {RULE}}}
.entry {{display:grid; grid-template-columns:14px 1.5fr repeat(3,.75fr) 1.9fr; gap:0 1.1rem;
  align-items:center; border-top:1px solid {RULE}; padding:.75rem 0}}
.entry i {{align-self:stretch; border-radius:2px}}
.entry strong {{font:700 1.12rem/1.2 'Red Hat Display',sans-serif}}
.entry b {{font:900 1.35rem/1.1 'Red Hat Display',sans-serif; display:block}}
.entry small {{color:{MUTED}; font-size:.84rem; line-height:1.25; display:block}}
@media (max-width:700px) {{
  .entry {{grid-template-columns:10px repeat(3,1fr); gap:.35rem .8rem}}
  .entry i {{grid-row:1 / span 3}} .entry .wide {{grid-column:2 / -1}}
}}
</style>"""


# Données ----------------------------------------------------------------------------------


@st.cache_data
def load_sales() -> pd.DataFrame:
    return pd.read_parquet(SALES)


@st.cache_data
def load_customers() -> pd.DataFrame:
    return segment_customers(load_sales())


@st.cache_data
def load_activity() -> tuple[pd.DataFrame, pd.DataFrame]:
    return monthly(load_sales()), cohorts(load_sales())


@st.cache_data
def load_moves() -> pd.DataFrame:
    return moves(load_sales(), load_customers())


@st.cache_data
def load_late() -> pd.DataFrame:
    return late_customers(load_sales(), load_customers())


@st.cache_data
def load_products(segment: str) -> pd.DataFrame:
    return favourite_products(load_sales(), load_customers(), segment)


@st.cache_resource
def load_recommender() -> Recommender:
    return Recommender(load_sales())


@st.cache_data
def load_results() -> dict[str, Any]:
    return json.loads(RESULTS.read_text(encoding="utf-8"))


# Mise en forme ----------------------------------------------------------------------------


def number(value: float) -> str:
    return f"{value:,.0f}".replace(",", "\u202f").replace("-", "\u2212")


def pounds(value: float) -> str:
    return number(value) + "\u00a0£"


def percent(value: float) -> str:
    return number(100 * value) + "\u00a0%"


def days(value: float) -> str:
    return f"{number(value)} jour{'s' if value >= 2 else ''}"


def month_name(period: pd.Period) -> str:
    return f"{MONTHS[period.month - 1]} {period.year}"


def facts(*items: tuple[str, str]) -> None:
    cells = "".join(f"<div><b>{value}</b><span>{text}</span></div>" for value, text in items)
    st.html(f'<div class="facts">{cells}</div>')


def legend(names: list[str]) -> None:
    st.html(" &emsp;".join(f"<span style='color:{COLORS[name]}'>■</span> {name}" for name in names))


def show(fig: go.Figure, height: int, **layout: Any) -> None:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 10, "t": 10, "b": 0},
        font={"family": "Red Hat Text, sans-serif", "size": 14, "color": INK},
        separators=",\u202f",
        dragmode=False,
        showlegend=False,
        hoverlabel={"bgcolor": INK, "font": {"color": "#FFFFFF"}},
    )
    fig.update_xaxes(gridcolor="#EAEEE6", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#EAEEE6", zeroline=False, automargin=True)
    fig.update_layout(**layout)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def bars(values: pd.Series, texts: list[str], colors: str | list[str]) -> go.Figure:
    """Barres horizontales, la première valeur en haut, chiffres écrits au bout."""
    fig = go.Figure(
        go.Bar(
            x=values,
            y=values.index,
            orientation="h",
            text=texts,
            textposition="outside",
            cliponaxis=False,
            marker={"color": colors},
            width=0.62,
            hoverinfo="skip",
        )
    )
    fig.update_xaxes(visible=False, range=[0, values.max() * 1.25])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def download(table: pd.DataFrame, name: str, label: str = "Télécharger (CSV)") -> None:
    st.download_button(
        label, table.to_csv(index=False).encode("utf-8-sig"), name, "text/csv", key=name
    )


# Pages ------------------------------------------------------------------------------------


def value_map(customers: pd.DataFrame, shown: int = 45) -> go.Figure:
    """Une case par client, groupée par segment. La surface est le montant des achats."""
    ids, labels, parents, values, colors, texts = [], [], [], [], [], []
    for name, color in COLORS.items():
        members = customers[customers["segment"] == name].sort_values("amount", ascending=False)
        ids.append(name)
        labels.append(name)
        parents.append("")
        values.append(members["amount"].sum())
        colors.append(color)
        texts.append(f"{number(len(members))} clients")
        top, rest = members.head(shown), members.iloc[shown:]
        for customer, amount in top["amount"].items():
            ids.append(f"client {customer}")
            labels.append(f"n° {customer}")
            parents.append(name)
            values.append(amount)
            colors.append(color)
            texts.append(pounds(amount))
        if len(rest):
            ids.append(f"autres {name}")
            labels.append(f"{number(len(rest))} autres clients")
            parents.append(name)
            values.append(rest["amount"].sum())
            colors.append(color)
            texts.append(pounds(rest["amount"].sum()))
    return go.Figure(
        go.Treemap(
            ids=ids,
            labels=labels,
            parents=parents,
            values=values,
            text=texts,
            branchvalues="total",
            textinfo="label",
            hovertemplate="<b>%{label}</b><br>%{value:,.0f} £<extra></extra>",
            marker={"colors": colors, "line": {"color": "#FFFFFF", "width": 1}},
            tiling={"pad": 1},
            pathbar={"visible": False},
        )
    )


def catalogue(table: pd.DataFrame, future: pd.DataFrame) -> None:
    """Un segment par ligne : poids, avenir mesuré, action."""
    rows = []
    for name, segment in table.iterrows():
        info, after = SEGMENTS[str(name)], future.loc[name]
        rows.append(
            f'<div class="entry"><i style="background:{COLORS[str(name)]}"></i>'
            f'<div class="wide"><strong>{html.escape(str(name))}</strong>'
            f"<small>{html.escape(info.meaning)}</small></div>"
            f"<div><b>{number(segment['customers'])}</b><small>clients</small></div>"
            f"<div><b>{percent(segment['amount_share'])}</b><small>des ventes</small></div>"
            f"<div><b>{percent(after['returned'])}</b><small>reviennent en 90 jours</small></div>"
            f'<div class="wide">{html.escape(info.action)}</div></div>'
        )
    st.html(f'<div class="catalogue">{"".join(rows)}</div>')


def overview_page() -> None:
    sales, customers = load_sales(), load_customers()
    half = concentration(customers["amount"])
    st.title(f"{number(half)} clients font la moitié des ventes")
    lost = load_late()
    facts(
        (number(len(customers)), "clients d'un grossiste en cadeaux britannique"),
        (pounds(customers["amount"].sum()), "d'achats en un an, retours déduits"),
        (number(sales.loc[sales["quantity"] > 0, "invoice"].nunique()), "commandes"),
        (number(len(lost)), "clients réguliers en retard sur leur rythme"),
    )
    st.header("Chaque case est un client, chaque couleur un segment")
    st.write("Plus la case est grande, plus le client achète.")
    show(value_map(customers), 470, margin={"l": 0, "r": 0, "t": 0, "b": 0})

    st.header("Que faire avec chacun")
    future = pd.DataFrame(load_results()["segments"]).set_index("segment")
    table = summarize(customers)
    catalogue(table, future)
    st.caption(
        "Le retour en 90 jours a été mesuré sur des clients classés en septembre 2011, puis "
        "suivis jusqu'en décembre."
    )
    export = customers.reset_index()[["customer", "segment", "amount", "orders", "recency"]]
    download(export, "clients_segments.csv", "Télécharger tous les clients et leur segment (CSV)")


def late_page() -> None:
    late = load_late()
    st.title(f"{number(len(late))} clients réguliers tardent à revenir")
    facts(
        (pounds(late["amount"].sum()), "d'achats en un an pour ces clients"),
        (
            days(late["interval"].median()),
            "entre deux commandes, d'habitude, pour un client typique de la liste",
        ),
        (days(late["recency"].median()), "de silence aujourd'hui"),
    )
    st.write(
        "Chaque client est comparé à son propre rythme. Il entre dans la liste quand son silence "
        "dure au moins deux fois plus longtemps que d'habitude."
    )

    st.header("Les plus gros sont à appeler en premier")
    chosen = st.pills(
        "Segment",
        [name for name in SEGMENTS if (late["segment"] == name).any()],
        selection_mode="multi",
        label_visibility="collapsed",
    )
    shown = late[late["segment"].isin(chosen)] if chosen else late
    fig = go.Figure()
    for name, group in shown.groupby("segment"):
        fig.add_scatter(
            x=group["interval"],
            y=group["recency"],
            mode="markers",
            marker={
                "size": group["amount"] ** 0.5 / 3.2 + 4,
                "color": COLORS[str(name)],
                "opacity": 0.75,
                "line": {"color": "#FFFFFF", "width": 1},
            },
            customdata=list(zip(group.index, group["amount"], strict=True)),
            hovertemplate="Client %{customdata[0]}<br>%{customdata[1]:,.0f} £ d'achats<br>"
            "commande tous les %{x:.0f} jours<br>silencieux depuis %{y:.0f} jours<extra></extra>",
        )
    edge = float(shown["interval"].max()) * 1.05
    fig.add_scatter(
        x=[0, edge],
        y=[0, 2 * edge],
        mode="lines",
        line={"color": MUTED, "dash": "dot", "width": 1},
        hoverinfo="skip",
    )
    fig.update_xaxes(title="Intervalle habituel entre deux commandes (jours)", range=[0, edge])
    fig.update_yaxes(title="Jours de silence", rangemode="tozero")
    legend([name for name in SEGMENTS if (shown["segment"] == name).any()])
    show(fig, 400)
    st.caption("Taille : montant des achats. Pointillé : deux fois le rythme habituel.")

    table = shown.reset_index()[
        ["customer", "segment", "amount", "orders", "interval", "recency", "delay"]
    ]
    picked = st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        height=380,
        on_select="rerun",
        selection_mode="single-row",
        key="late",
        column_config={
            "customer": st.column_config.NumberColumn("Client", format="%d"),
            "segment": "Segment",
            "amount": st.column_config.ProgressColumn(
                "Achats", format="%.0f £", min_value=0, max_value=float(late["amount"].max())
            ),
            "orders": "Commandes",
            "interval": st.column_config.NumberColumn("Commande tous les", format="%.0f jours"),
            "recency": st.column_config.NumberColumn("Silence", format="%d jours"),
            "delay": st.column_config.NumberColumn("Retard", format="x %.1f"),
        },
    )
    download(table.round(1), "clients_a_relancer.csv")
    if picked["selection"]["rows"]:
        st.session_state["customer"] = int(table.loc[picked["selection"]["rows"][0], "customer"])
        st.switch_page(PAGES["customer"])


def activity_page() -> None:
    sales = load_sales()
    months, kept = load_activity()
    names = [month_name(period) for period in months.index]
    best = months["amount"].idxmax()
    autumn = months.loc["2011-09":"2011-11", "amount"].sum() / months["amount"].sum()
    st.title(f"L'automne fait {percent(autumn)} des ventes")
    facts(
        (month_name(best), f"meilleur mois, avec {pounds(months['amount'].max())}"),
        (pounds(months["amount"].sum() / months["orders"].sum()), "par commande en moyenne"),
        (number(months["customers"].mean()), "clients actifs par mois en moyenne"),
    )

    st.header("Les ventes montent parce que plus de clients commandent")
    left, right = st.columns(2, gap="large")
    colors = [GREEN if period in months.index[-3:] else "#BFD3C5" for period in months.index]
    for place, column, title, write in (
        (left, "amount", "Ventes par mois", lambda v: f"{v / 1000:.0f} k£"),
        (right, "customers", "Clients actifs", number),
        (left, "basket", "Montant d'une commande", pounds),
        (right, "new", "Nouveaux clients", number),
    ):
        with place:
            st.markdown(f"**{title}**")
            values = months[column] if column != "new" else months[column].iloc[1:]
            fig = go.Figure(
                go.Bar(
                    x=names[-len(values) :],
                    y=values,
                    marker_color=colors[-len(values) :],
                    customdata=[write(value) for value in values],
                    hovertemplate="%{x} : %{customdata}<extra></extra>",
                )
            )
            fig.update_yaxes(nticks=4)
            fig.update_xaxes(showgrid=False, tickangle=-45)
            show(fig, 230, bargap=0.25)
    st.caption(
        "En foncé, septembre à novembre 2011. Décembre 2011 est incomplet et n'est pas montré. "
        "Décembre 2010, premier mois des données, ne permet pas de compter les nouveaux clients."
    )

    first = kept.iloc[1:, 0].mean()
    st.header(f"Un nouveau client sur {number(1 / first)} rachète le mois suivant")
    st.write("Part des clients qui commandent, selon leur mois d'arrivée.")
    fig = go.Figure(
        go.Heatmap(
            z=100 * kept,
            x=kept.columns,
            y=[
                "avant janv. 2011" if i == 0 else month_name(period)
                for i, period in enumerate(kept.index)
            ],
            texttemplate="%{z:.0f}",
            colorscale=[[0, "#F1F4EC"], [1, GREEN]],
            zmin=10,
            zmax=50,
            showscale=False,
            xgap=2,
            ygap=2,
            hovertemplate="Arrivés en %{y}<br>%{z:.0f} % commandent %{x} mois après<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(title="Mois écoulés depuis la première commande", dtick=1, showgrid=False)
    show(fig, 400)

    bought = sales[sales["quantity"] > 0]
    products = bought.groupby("name")["amount"].sum().sort_values(ascending=False)
    needed = concentration(products, 0.8)
    st.header(f"{number(needed)} produits sur {number(len(products))} font 80 % des ventes")
    returns = -sales[sales["quantity"] < 0].groupby("name")["amount"].sum()
    table = pd.DataFrame(
        {
            "amount": products,
            "customers": bought.groupby("name")["customer"].nunique(),
            "returned": 100 * returns.reindex(products.index).fillna(0) / products,
        }
    ).nlargest(100, "amount")
    st.dataframe(
        table.reset_index(),
        hide_index=True,
        width="stretch",
        height=380,
        column_config={
            "name": "Produit",
            "amount": st.column_config.ProgressColumn(
                "Ventes", format="%.0f £", min_value=0, max_value=float(products.max())
            ),
            "customers": "Clients",
            "returned": st.column_config.NumberColumn("Retourné", format="%.1f %%"),
        },
    )
    st.caption("Les 100 produits les plus vendus.")


def segment_page() -> None:
    customers = load_customers()
    table = summarize(customers)
    st.title("Comprendre un segment")
    name = st.pills(
        "Segment", list(table.index), default="À ne pas perdre", label_visibility="collapsed"
    )
    name = name or "À ne pas perdre"
    segment = table.loc[name]
    st.html(
        f'<div style="border-left:14px solid {COLORS[name]}; padding:.2rem 0 .2rem 1rem;'
        f'font-size:1.15rem">{SEGMENTS[name].meaning}<br><b>{SEGMENTS[name].action}</b></div>'
    )
    facts(
        (number(segment["customers"]), f"clients, {percent(segment['customer_share'])} du total"),
        (percent(segment["amount_share"]), "des ventes"),
        (pounds(segment["median_amount"]), "d'achats pour un client typique"),
        (days(segment["median_recency"]), "depuis sa dernière commande"),
    )

    flow = load_moves()
    origin = flow.loc[name]
    stayed = origin[name] / origin.sum()
    st.header(f"Trois mois plus tard, {percent(stayed)} y sont encore")
    st.write(f"Où sont passés les {number(origin.sum())} clients qui étaient dans ce segment.")
    shares = origin / origin.sum()
    show(bars(shares, [percent(v) for v in shares], [COLORS[n] for n in shares.index]), 230)

    products = load_products(name)
    st.header("Ce qu'ils achètent plus que les autres")
    typical = products[products["gap"] > 0].nlargest(8, "gap")
    if len(typical) < 3:
        st.write(
            "Aucun produit ne les distingue : ils achètent moins de références que les autres."
        )
    else:
        fig = go.Figure()
        for product, row in typical.iterrows():
            fig.add_shape(
                type="line",
                x0=100 * row["elsewhere"],
                x1=100 * row["share"],
                y0=product,
                y1=product,
                line={"color": RULE, "width": 4},
            )
        for column, color, text in (
            ("elsewhere", "#A9B0A8", "autres clients"),
            ("share", COLORS[name], name),
        ):
            fig.add_scatter(
                x=100 * typical[column],
                y=typical.index,
                mode="markers",
                marker={"size": 14, "color": color},
                hovertemplate="%{y}<br>" + text + " : %{x:.0f} %<extra></extra>",
            )
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(ticksuffix=" %", rangemode="tozero")
        st.html(
            f"<span style='color:{COLORS[name]}'>●</span> {name} &emsp;"
            "<span style='color:#A9B0A8'>●</span> autres clients"
        )
        show(fig, 360)
        st.caption("Part des clients qui ont acheté le produit au moins une fois.")


def customer_page() -> None:
    sales, customers = load_sales(), load_customers()
    ranked = customers.sort_values("amount", ascending=False)
    st.title("La fiche d'un client")
    if st.session_state.get("customer") not in ranked.index:
        st.session_state["customer"] = int(ranked.index[0])
    customer = st.selectbox(
        "Numéro de client, du plus gros au plus petit", ranked.index, key="customer"
    )
    profile = customers.loc[customer]
    name = profile["segment"]
    st.html(
        f'<div style="border-left:14px solid {COLORS[name]}; padding:.2rem 0 .2rem 1rem;'
        f'font-size:1.15rem"><b>{name}</b><br>{SEGMENTS[name].action}</div>'
    )
    pace = rhythm(sales, customers)
    items = [
        (pounds(profile["amount"]), "d'achats en un an"),
        (number(profile["orders"]), "commandes"),
        (days(profile["recency"]), "depuis la dernière"),
    ]
    if customer in pace.index:
        items.append(
            (f"{number(pace.loc[customer, 'interval'])} jours", "entre deux commandes d'habitude")
        )
    facts(*items)

    history = sales[sales["customer"] == customer]
    bought = history[history["quantity"] > 0]
    orders = bought.groupby(bought["date"].dt.normalize())["amount"].sum()
    st.header("Ses commandes")
    fig = go.Figure(
        go.Bar(
            x=orders.index,
            y=orders,
            width=86400000 * 3,
            marker_color=COLORS[name],
            hovertemplate="%{x|%d/%m/%Y} : %{y:,.0f} £<extra></extra>",
        )
    )
    fig.update_xaxes(
        range=[sales["date"].min(), sales["date"].max()], tickformat="%m/%Y", showgrid=False
    )
    fig.update_yaxes(ticksuffix=" £", tickformat=",.0f", nticks=4)
    show(fig, 230)

    left, right = st.columns(2, gap="large")
    with left:
        st.header("À lui proposer")
        products = load_recommender().recommend(customer, 6)
        if products.empty:
            st.write("Pas assez d'achats pour une recommandation.")
        for row in products.itertuples():
            st.html(
                f"<div style='border-top:1px solid {RULE}; padding:.5rem 0'><b>"
                f"{html.escape(row.product)}</b><br><span style='color:{MUTED}'>parce qu'il a "
                f"acheté {html.escape(row.because)}</span></div>"
            )
    with right:
        st.header("Ce qu'il achète le plus")
        top = history.groupby("name")[["amount", "quantity"]].sum().nlargest(8, "amount")
        st.dataframe(
            top.reset_index(),
            hide_index=True,
            width="stretch",
            column_config={
                "name": "Produit",
                "amount": st.column_config.NumberColumn("Achats", format="%.0f £"),
                "quantity": "Quantité",
            },
        )


def reliability_page() -> None:
    results = load_results()
    segments = pd.DataFrame(results["segments"]).set_index("segment")
    scores = results["recommendations"]
    st.title("Les segments annoncent bien la suite")
    st.write(
        f"Le classement est arrêté au {pd.Timestamp(results['cutoff']):%d/%m/%Y}. On regarde "
        "ensuite ce que les clients ont vraiment fait pendant 90 jours."
    )
    left, right = st.columns(2, gap="large")
    colors = [COLORS[name] for name in segments.index]
    with left:
        st.header("Clients revenus")
        show(bars(segments["returned"], [percent(v) for v in segments["returned"]], colors), 260)
    with right:
        st.header("Dépense moyenne ensuite")
        show(bars(segments["spent"], [pounds(v) for v in segments["spent"]], colors), 260)

    st.header(
        f"Les conseils touchent juste pour {percent(scores['similar_customers'])} des clients"
    )
    st.write(
        f"Part des {number(scores['customers'])} clients revenus qui ont acheté au moins un des "
        "10 produits conseillés. Seuls comptent les produits qu'ils n'avaient jamais achetés."
    )
    rates = pd.Series(
        {
            "Conseils personnalisés": scores["similar_customers"],
            "Meilleures ventes": scores["best_sellers"],
        }
    )
    show(bars(rates, [percent(v) for v in rates], [GREEN, "#A9B0A8"]), 140)
    st.caption("Données : Online Retail, UCI, décembre 2010 à décembre 2011.")


PAGES = {
    "overview": st.Page(overview_page, title="Vue d'ensemble", default=True),
    "late": st.Page(late_page, title="À relancer", url_path="relances"),
    "segments": st.Page(segment_page, title="Segments", url_path="segments"),
    "activity": st.Page(activity_page, title="Activité", url_path="activite"),
    "customer": st.Page(customer_page, title="Un client", url_path="client"),
    "reliability": st.Page(reliability_page, title="Fiabilité", url_path="fiabilite"),
}


def main() -> None:
    st.set_page_config(page_title="Segmentation client", page_icon="🛍️", layout="wide")
    st.html(STYLE)
    # Réaffecter garde le client choisi d'une page à l'autre.
    if "customer" in st.session_state:
        st.session_state["customer"] = st.session_state["customer"]
    st.navigation(list(PAGES.values())).run()


main()
