"""Every text of every tool has an Arabic one."""
import re

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.text import Text

import arabic  # noqa: F401
import app
from calcsheet.language import Language, find, tr, tr_figure

OK = re.compile(r"[\u0600-\u06ff]")
SAME = {"Pratt", "Howe", "Warren", "PWM", "Kp", "Ki", "Kd", "Kv"}


@pytest.mark.parametrize("tool", app.CALCULATORS, ids=lambda c: c.name)
def test_tool_is_in_arabic(tool):
    result = tool.run(**{f.key: f.default for f in tool.fields})
    texts = [tool.name, tool.group, tool.summary, *(f.label for f in tool.fields), *(c for f in tool.fields for c in f.choices or ()), *(s.name for s in result.steps), *(t for c in result.checks for t in (c.name, c.detail)), *result.notes]
    missing = [t for t in texts if re.search(r"[A-Za-z]{3}", t) and t not in SAME and not OK.search(find(t) or "") and not re.fullmatch(r"[\W\d_]*(?:[a-zA-Zₐ-ₜ]{1,3}\b[\W\d_]*)+", t)]
    assert not missing, missing


@pytest.mark.parametrize("tool", app.CALCULATORS, ids=lambda c: c.name)
def test_picture_is_in_arabic_and_can_be_drawn(tool):
    result, figure = tool.run(**{f.key: f.default for f in tool.fields}), Figure()
    FigureCanvasAgg(figure)
    if result.plot:
        result.plot(figure)
        Language.arabic = True
        try:
            tr_figure(figure)
        finally:
            Language.arabic = False
        figure.canvas.draw()
        words = [t.get_text() for t in figure.findobj(Text) if re.search(r"[A-Za-z]{4}", t.get_text().replace("mathdefault", "").replace("times", "")) and not OK.search(t.get_text())]
        assert not words, words


def test_english_stays_english():
    assert tr("Home") == "Home"
