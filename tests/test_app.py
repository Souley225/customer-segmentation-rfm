from streamlit.testing.v1 import AppTest

from src.segments import SEGMENTS


def test_every_page_renders_for_every_segment():
    app = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not app.exception
    for name in SEGMENTS:
        app.selectbox[0].select(name).run()
        assert not app.exception
