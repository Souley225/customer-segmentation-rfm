"""Chaque page s'affiche, pour chaque segment, sans navigateur."""

import pytest
from streamlit.testing.v1 import AppTest

from src.segments import SEGMENTS


def open_page(name: str) -> AppTest:
    script = f"""
import runpy
import streamlit as st
st.navigation = lambda *_, **__: type("Page", (), {{"run": lambda self: None}})()
runpy.run_path("app.py")["{name}"]()
"""
    return AppTest.from_string(script, default_timeout=60).run()


@pytest.mark.parametrize(
    "name",
    ["overview_page", "late_page", "activity_page", "customer_page", "reliability_page"],
)
def test_page_renders(name):
    app = open_page(name)
    assert not app.exception
    assert app.title


def test_every_segment_renders():
    app = open_page("segment_page")
    for name in SEGMENTS:
        app.button_group[0].set_value([name]).run()
        assert not app.exception
