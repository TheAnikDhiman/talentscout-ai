from streamlit.testing.v1 import AppTest


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception


def test_ui():
    at = AppTest.from_file("../app.py", default_timeout=35).run()
    assert not at.exception
    click(at, "Engineer in Texas")
    click(at, "Start research")
    assert at.session_state["pause"]["kind"] == "clarify"
    at.text_input[-1].input("Software Engineer in Austin")
    click(at, "Continue")
    assert at.metric[0].value == "31"
    assert len(at.get("download_button")) == 2
    click(at, "Clear session")
    assert not at.metric
