import pandas as pd
import pytest

from src.analytics import (
    LATE,
    cohorts,
    concentration,
    favourite_products,
    late_customers,
    monthly,
    moves,
    rhythm,
)
from src.data import SALES
from src.segments import segment_customers


@pytest.fixture(scope="module")
def sales() -> pd.DataFrame:
    return pd.read_parquet(SALES)


@pytest.fixture(scope="module")
def customers(sales) -> pd.DataFrame:
    return segment_customers(sales)


def test_incomplete_last_month_is_dropped(sales):
    months = monthly(sales)
    assert str(months.index[-1]) == "2011-11"
    november = sales[sales["date"].dt.to_period("M") == "2011-11"]
    assert months["amount"].iloc[-1] == pytest.approx(november["amount"].sum())


def test_cohort_shares_are_shares(sales):
    table = cohorts(sales)
    assert table.min().min() > 0 and table.max().max() <= 1


def test_rhythm_of_a_known_customer():
    dates = pd.to_datetime(["2011-01-01", "2011-01-11", "2011-01-21"])
    sales = pd.DataFrame({"customer": 1, "date": dates, "quantity": 1})
    customers = pd.DataFrame({"recency": [40]}, index=pd.Index([1], name="customer"))
    row = rhythm(sales, customers).loc[1]
    assert (row["interval"], row["delay"]) == (10, 4)


def test_late_customers_broke_their_own_rhythm(sales, customers):
    late = late_customers(sales, customers)
    assert (late["recency"] >= LATE * late["interval"]).all()
    assert late["amount"].is_monotonic_decreasing


def test_moves_count_each_customer_once(sales, customers):
    then = sales["date"].max().normalize() - pd.Timedelta(days=90)
    before = segment_customers(sales[sales["date"] < then], then)
    known = before.index.isin(customers.index).sum()
    assert moves(sales, customers).to_numpy().sum() == known


def test_favourite_products_share(sales, customers):
    table = favourite_products(sales, customers, "Champions")
    name = table["share"].idxmax()
    members = customers.index[customers["segment"] == "Champions"]
    buyers = sales[(sales["name"] == name) & (sales["quantity"] > 0)]["customer"].unique()
    assert table.loc[name, "share"] == pytest.approx(members.isin(buyers).mean())


def test_concentration():
    assert concentration(pd.Series([5, 1, 1, 1, 1, 1])) == 1
    assert concentration(pd.Series([1, 1, 1, 1])) == 2
