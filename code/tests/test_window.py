"""A saved case opens again with the same inputs and the same result."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import app
from calcsheet.gui import MainWindow, QApplication


def test_save_and_open(tmp_path):
    keep = QApplication.instance() or QApplication([])
    window = MainWindow("Test", app.CALCULATORS)
    window.select(1)
    field = next(f for f in app.CALCULATORS[1].fields if f.kind == "number")
    window.widgets[field.key].setText(f"{float(field.default) * 1.1:g}")
    window.solve()
    inputs, result, file = window.raw(), window.output.toPlainText(), tmp_path / "case.json"
    window.save_case(str(file))
    window.select(0)
    window.open_case(str(file))
    assert window.calc is app.CALCULATORS[1] and window.raw() == inputs and window.output.toPlainText() == result
    file.write_text("[]")
    window.open_case(str(file))
    assert window.error.text()
    assert keep
