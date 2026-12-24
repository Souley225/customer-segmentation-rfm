import pandas as pd

from src.data import clean


def raw(*lines: tuple) -> pd.DataFrame:
    columns = ["InvoiceNo", "StockCode", "Quantity", "UnitPrice", "CustomerID", "InvoiceDate"]
    frame = pd.DataFrame(lines, columns=columns)
    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
    return frame.assign(Description="THING")


def test_cancelled_order_disappears():
    # Cas réel : 80 995 oiseaux en papier commandés puis annulés le jour même.
    sales = clean(
        raw(
            ("1", "23843", 80995, 2.08, 16446.0, "2011-12-09 09:15"),
            ("C2", "23843", -80995, 2.08, 16446.0, "2011-12-09 09:27"),
            ("3", "22197", 1, 1.65, 16446.0, "2011-05-18 09:52"),
        )
    )
    assert sales["invoice"].tolist() == ["3"]


def test_one_return_cancels_only_one_purchase():
    sales = clean(
        raw(
            ("1", "22197", 5, 1.0, 1.0, "2011-01-01"),
            ("2", "22197", 5, 1.0, 1.0, "2011-02-01"),
            ("C3", "22197", -5, 1.0, 1.0, "2011-03-01"),
        )
    )
    assert sales["quantity"].tolist() == [5]


def test_partial_return_is_deducted():
    sales = clean(
        raw(
            ("1", "22197", 5, 2.0, 1.0, "2011-01-01"),
            ("C2", "22197", -2, 2.0, 1.0, "2011-02-01"),
        )
    )
    assert sales["amount"].sum() == 6


def test_postage_unknown_customers_and_free_lines_are_removed():
    sales = clean(
        raw(
            ("1", "POST", 1, 18.0, 1.0, "2011-01-01"),
            ("2", "22197", 1, 1.0, None, "2011-01-01"),
            ("3", "22197", 1, 0.0, 1.0, "2011-01-01"),
            ("4", "85123A", 1, 1.0, 1.0, "2011-01-01"),
        )
    )
    assert sales["product"].tolist() == ["85123A"]
