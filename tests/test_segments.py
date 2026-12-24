import pandas as pd
import pytest

from src.data import SALES
from src.recommend import Recommender
from src.segments import SEGMENTS, name_segment, segment_customers, summarize


@pytest.fixture(scope="module")
def sales() -> pd.DataFrame:
    return pd.read_parquet(SALES)


@pytest.mark.parametrize(
    ("recency", "value", "expected"),
    [
        (5, 5, "Champions"),
        (4, 4, "Champions"),
        (3, 5, "Réguliers"),
        (5, 3, "Réguliers"),
        (5, 2.5, "Petits acheteurs récents"),
        (2, 4, "À ne pas perdre"),
        (2, 3.5, "En sommeil"),
    ],
)
def test_segment_rules(recency, value, expected):
    assert name_segment(recency, value) == expected


def test_every_customer_has_a_segment_and_shares_add_up(sales):
    customers = segment_customers(sales)
    table = summarize(customers)
    assert set(customers["segment"]) == set(SEGMENTS)
    assert table["customers"].sum() == len(customers)
    assert table["amount_share"].sum() == pytest.approx(1)


def test_customer_who_cancelled_everything_is_not_a_champion(sales):
    assert segment_customers(sales).loc[16446, "segment"] != "Champions"


def test_recommendations_are_new_products_explained_by_a_purchase(sales):
    model = Recommender(sales)
    customer = segment_customers(sales)["amount"].idxmax()
    owned = set(sales.loc[sales["customer"] == customer, "name"])
    advice = model.recommend(customer)
    assert len(advice) == 5
    assert not owned & set(advice["product"])
    assert set(advice["because"]) <= owned


def test_unknown_customer_gets_no_recommendation(sales):
    assert Recommender(sales).recommend(-1).empty
