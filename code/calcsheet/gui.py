"""PySide6 desktop interface for any list of Calculators."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QStackedWidget, QTextBrowser, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .core import Calculator, InputError, to_markdown
from .language import Language, tr, tr_figure

STYLE = """
* { font-family: 'Segoe UI'; font-size: 10pt; color: #17242d; }
QMainWindow, QScrollArea, QWidget#panel { background: #f3f6f7; border: none; }
QTreeWidget { background: #17323f; border: none; padding: 10px 4px; }
QTreeWidget::item { color: #dbe7ec; padding: 6px 4px; }
QTreeWidget::item:selected { background: #2b5668; color: white; }
QLineEdit, QComboBox, QPlainTextEdit { background: white; border: 1px solid #b9c7ce; border-radius: 3px; padding: 5px; }
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border: 1px solid #0d6e8c; }
QPlainTextEdit { font-family: Consolas; }
QPushButton { background: #0d6e8c; color: white; border: none; border-radius: 3px; padding: 8px 14px; }
QPushButton:hover { background: #0a5a73; }
QTextBrowser { background: white; border: 1px solid #d3dde2; }
QSplitter::handle { background: #d3dde2; }
QSplitter::handle:horizontal { width: 1px; }
QSplitter::handle:vertical { height: 1px; }
QLabel#title { font-size: 17pt; font-weight: 600; }
QLabel#app { font-size: 30pt; font-weight: 700; }
QLabel#tagline { font-size: 13pt; color: #4a5d68; }
QToolButton { background: white; border: 1px solid #d3dde2; border-radius: 10px; padding: 12px; font-size: 11pt; font-weight: 600; }
QToolButton:hover, QToolButton:focus { border: 2px solid #0d6e8c; }
QLabel#summary { color: #4a5d68; }
QLabel#error { color: #a32313; font-weight: 600; }
"""


def thumbnail(calc: Calculator, width: int, height: int) -> QPixmap:
    """A small picture of what a tool shows with its default inputs."""
    figure = Figure(figsize=(width / 62, height / 62), dpi=124, layout="constrained", facecolor="white")
    canvas = FigureCanvasAgg(figure)
    result = calc.run(**{f.key: f.default for f in calc.fields})
    if result.plot:
        result.plot(figure)
        tr_figure(figure)
    canvas.draw()
    w, h = canvas.get_width_height()
    picture = QPixmap.fromImage(QImage(bytes(canvas.buffer_rgba()), w, h, QImage.Format_RGBA8888))
    return picture.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class Home(QScrollArea):
    """The first screen: every tool with a small picture. The pictures are drawn one by one."""

    def __init__(self, title: str, tagline: str, calculators: list[Calculator], open_tool, change_language):
        super().__init__(widgetResizable=True)
        self.calculators, self.buttons = calculators, []
        page = QWidget(objectName="panel")
        column = QVBoxLayout(page)
        column.setContentsMargins(40, 32, 40, 32)
        column.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(QLabel(title, objectName="app"))
        top.addStretch(1)
        self.language = QPushButton("English" if Language.arabic else "العربية")
        self.language.clicked.connect(change_language)
        top.addWidget(self.language)
        column.addLayout(top)
        column.addWidget(QLabel(tr(tagline), objectName="tagline"))
        column.addSpacing(18)
        grid = QGridLayout()
        grid.setSpacing(16)
        columns = 2 if len(calculators) == 2 else 3 if len(calculators) <= 9 else 5
        self.size_ = QSize(*{2: (430, 270), 3: (290, 185), 5: (150, 96)}[columns])
        for index, calc in enumerate(calculators):
            button = QToolButton(text=tr(calc.name), toolTip=tr(calc.summary), toolButtonStyle=Qt.ToolButtonTextUnderIcon)
            button.setIconSize(self.size_)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            button.setFixedHeight(self.size_.height() + 52)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _=False, i=index: open_tool(i))
            self.buttons.append(button)
            grid.addWidget(button, index // columns, index % columns)
        column.addLayout(grid)
        column.addStretch(1)
        self.setWidget(page)
        self.timer = QTimer(self, interval=0)
        self.timer.timeout.connect(self.draw_next)
        self.timer.start()

    def draw_next(self) -> bool:
        waiting = [i for i, b in enumerate(self.buttons) if b.icon().isNull()]
        if not waiting:
            self.timer.stop()
            return False
        self.buttons[waiting[0]].setIcon(QIcon(thumbnail(self.calculators[waiting[0]], self.size_.width(), self.size_.height())))
        return True


class MainWindow(QMainWindow):
    def __init__(self, title: str, calculators: list[Calculator], tagline: str = "", accent: str = "#0d6e8c", side: str = "#17323f"):
        super().__init__()
        self.setWindowTitle(title)
        self.resize(1320, 840)
        self.start = (title, calculators, tagline)
        self.setStyleSheet(STYLE.replace("#0d6e8c", accent).replace("#0a5a73", accent).replace("#17323f", side).replace("#2b5668", accent))
        self.timer = QTimer(self, singleShot=True, interval=350)
        self.timer.timeout.connect(self.solve)
        self.build()

    def change_language(self) -> None:
        Language.arabic = not Language.arabic
        QSettings("Abdallah Soliman", "calcsheet").setValue("language", "ar" if Language.arabic else "en")
        self.build()

    def build(self) -> None:
        title, calculators, tagline = self.start
        QApplication.instance().setLayoutDirection(Qt.RightToLeft if Language.arabic else Qt.LeftToRight)
        self.calculators = calculators
        self.calc: Calculator | None = None
        self.result = None
        self.widgets: dict[str, QWidget] = {}

        self.tree = QTreeWidget(headerHidden=True)
        self.tree.setMinimumWidth(235)
        self.home_item = QTreeWidgetItem(self.tree, [tr("Home")])
        groups: dict[str, QTreeWidgetItem] = {}
        for index, calc in enumerate(calculators):
            if calc.group not in groups:
                groups[calc.group] = QTreeWidgetItem(self.tree, [tr(calc.group)])
                groups[calc.group].setFlags(Qt.ItemIsEnabled)
            QTreeWidgetItem(groups[calc.group], [tr(calc.name)]).setData(0, Qt.UserRole, index)
        self.tree.expandAll()
        self.tree.currentItemChanged.connect(self._picked)

        self.title, self.summary, self.error = QLabel(), QLabel(), QLabel()
        for label, name in ((self.title, "title"), (self.summary, "summary"), (self.error, "error")):
            label.setObjectName(name)
            label.setWordWrap(True)
        self.form_scroll = QScrollArea(widgetResizable=True)
        buttons = QWidget(objectName="panel")
        line = QHBoxLayout(buttons)
        line.setContentsMargins(0, 0, 0, 0)
        for text, action in (("Export report", self.export), ("Save", self.save_case), ("Open", self.open_case)):
            button = QPushButton(tr(text))
            button.clicked.connect(lambda _=False, a=action: a())
            line.addWidget(button)
        middle = QWidget(objectName="panel")
        column = QVBoxLayout(middle)
        column.setContentsMargins(20, 18, 14, 16)
        for widget in (self.title, self.summary, self.form_scroll, self.error, buttons):
            column.addWidget(widget, 1 if widget is self.form_scroll else 0)

        self.figure = Figure(layout="constrained", facecolor="white")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(320, 240)
        self.output = QTextBrowser()
        right = QSplitter(Qt.Vertical)
        right.addWidget(self.canvas)
        right.addWidget(self.output)
        right.setSizes([430, 410])

        tool = QSplitter()
        tool.addWidget(middle)
        tool.addWidget(right)
        tool.setSizes([380, 700])
        self.home = Home(title, tagline, calculators, self.select, self.change_language)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.home)
        self.pages.addWidget(tool)
        split = QSplitter()
        split.addWidget(self.tree)
        split.addWidget(self.pages)
        split.setSizes([240, 1080])
        holder = QWidget(objectName="panel")
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(split)
        self.setCentralWidget(holder)
        self.tree.setCurrentItem(self.home_item)

    def _picked(self, item, _previous=None):
        if item is self.home_item:
            self.pages.setCurrentIndex(0)
            return
        index = item.data(0, Qt.UserRole) if item else None
        if index is not None:
            self.show_calculator(self.calculators[index])
            self.pages.setCurrentIndex(1)

    def select(self, index: int) -> None:
        for g in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(g)
            for c in range(group.childCount()):
                if group.child(c).data(0, Qt.UserRole) == index:
                    self.tree.setCurrentItem(group.child(c))

    def show_calculator(self, calc: Calculator) -> None:
        self.calc = calc
        self.title.setText(tr(calc.name))
        self.summary.setText(tr(calc.summary))
        self.widgets = {}
        page, boxes = QWidget(objectName="panel"), QWidget(objectName="panel")
        column = QVBoxLayout(page)                  # the boxes stay together at the top, and the empty place is below
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(boxes)
        column.addStretch(1)
        form = QFormLayout(boxes)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        if calc.examples:
            self.examples = QComboBox()
            self.examples.addItem(tr("Choose an example"))
            for name, inputs in calc.examples:
                self.examples.addItem(tr(name), inputs)
            self.examples.setAccessibleName(tr("Ready examples"))
            self.examples.activated.connect(self.use_example)
            form.addRow(tr("Ready examples"), self.examples)
        for f in calc.fields:
            if f.kind == "choice":
                widget = QComboBox()
                for choice in f.choices:
                    widget.addItem(tr(choice), choice)
                widget.setCurrentIndex(f.choices.index(f.default))
                widget.currentTextChanged.connect(lambda _: self.timer.start())
            elif f.kind == "text":
                widget = QPlainTextEdit(str(f.default).strip())
                widget.setLayoutDirection(Qt.LeftToRight)
                widget.setMinimumHeight(210) if "\n" in str(f.default).strip() else widget.setFixedHeight(64)
                widget.textChanged.connect(self.timer.start)
            else:
                widget = QLineEdit(f"{f.default:g}")
                widget.textChanged.connect(lambda _: self.timer.start())
            widget.setAccessibleName(tr(f.label))
            self.widgets[f.key] = widget
            label = f"{tr(f.label)} [{f.unit}]" if f.unit else tr(f.label)
            if f.kind == "text":                    # the full width, so that lines do not break
                form.addRow(QLabel(label))
                form.addRow(widget)
            else:
                form.addRow(label, widget)
        self.form_scroll.setWidget(page)
        self.solve()

    def raw(self) -> dict:
        read = {QComboBox: lambda w: w.currentData(), QPlainTextEdit: lambda w: w.toPlainText(),
                QLineEdit: lambda w: w.text()}
        return {key: read[type(w)](w) for key, w in self.widgets.items()}

    def solve(self) -> None:
        self.timer.stop()
        self.figure.clear()
        self.result = None
        try:
            self.result = self.calc.run(**self.raw())
        except (InputError, ZeroDivisionError, OverflowError) as exc:
            message = str(exc) if isinstance(exc, InputError) else "These inputs have no finite solution."
            self.error.setText(tr(message))
            self.output.setHtml(f"<p>{tr('Correct the input named on the left to see results.')}</p>")
            self.canvas.draw_idle()
            return
        self.error.clear()
        if self.result.plot:
            self.result.plot(self.figure)
            tr_figure(self.figure)
        else:
            self.figure.text(0.5, 0.5, tr("This calculation has no diagram."), ha="center", color="#4a5d68")
        self.canvas.draw_idle()
        self.output.setHtml(self._html())

    def _html(self) -> str:
        esc, side = html.escape, "left" if Language.arabic else "right"
        parts = ['<div dir="rtl">' if Language.arabic else "<div>"]
        for c in self.result.checks:
            color, word = ("#176b45", "PASS") if c.ok else ("#a32313", "FAIL")
            parts.append(f"<p><b style='color:{color}'>{tr(word)}</b> &nbsp;<b>{esc(tr(c.name))}</b>: {esc(tr(c.detail))}</p>")
        parts.append("<table width='100%' cellpadding='6' cellspacing='0'>")
        for i, s in enumerate(self.result.steps):
            shade = "#f3f6f7" if i % 2 == 0 else "#ffffff"
            parts.append(f"<tr bgcolor='{shade}'><td>{esc(tr(s.name))}</td><td style='color:#4a5d68' dir='ltr' align='{"right" if Language.arabic else "left"}'>{esc(tr(s.formula))}</td>"
                         f"<td align='{side}' dir='ltr'><b>{esc(tr(s.shown()))}</b></td></tr>")
        parts.append("</table>")
        parts += [f"<p style='color:#4a5d68'>{esc(tr(n))}</p>" for n in self.result.notes]
        if self.calc.reference:
            parts.append(f"<p style='color:#4a5d68'>{tr("Reference")}: {esc(self.calc.reference)}</p>")
        return "".join(parts) + "</div>"

    def save_case(self, name: str = "") -> None:
        """Keep the inputs in a small file, so the same case can be opened again."""
        name = name or QFileDialog.getSaveFileName(self, tr("Save"), f"{self.calc.name}.json", "JSON (*.json)")[0]
        if name:
            Path(name).write_text(json.dumps({"app": self.start[0], "tool": self.calc.name, "inputs": self.raw()}, ensure_ascii=False, indent=1), encoding="utf-8")

    def open_case(self, name: str = "") -> None:
        name = name or QFileDialog.getOpenFileName(self, tr("Open"), "", "JSON (*.json)")[0]
        if not name:
            return
        try:
            case = json.loads(Path(name).read_text(encoding="utf-8"))
            index = [c.name for c in self.calculators].index(case["tool"])
            inputs = {k: str(v) for k, v in case["inputs"].items()}
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            self.error.setText(tr("This file is not a saved case of this app."))
            return
        self.select(index)
        self.fill(inputs)

    def use_example(self, number: int) -> None:
        """Fill in a ready example. What it does not name goes back to the normal value."""
        if number > 0:
            self.fill({f.key: f"{f.default:g}" if f.kind == "number" else str(f.default).strip() for f in self.calc.fields} | self.examples.itemData(number))

    def fill(self, inputs: dict[str, str]) -> None:
        for key, value in inputs.items():
            widget = self.widgets.get(key)
            if isinstance(widget, QComboBox):
                widget.setCurrentIndex(max(0, widget.findData(value)))
            elif isinstance(widget, QPlainTextEdit):
                widget.setPlainText(value)
            elif widget:
                widget.setText(value)
        self.solve()

    def export(self) -> None:
        if not self.result:
            return
        name, _ = QFileDialog.getSaveFileName(self, "Export report", f"{self.calc.name}.md", "Markdown (*.md)")
        if name:
            path = Path(name)
            path.write_text(to_markdown(self.calc, self.raw(), self.result), encoding="utf-8")
            if self.result.plot:
                self.figure.savefig(path.with_suffix(".png"), dpi=160)


def launch(title: str, calculators: list[Calculator], **look) -> int:
    """Open the app. `--arabic` starts it in Arabic. `--shots DIR` saves the home screen and one picture per calculator, then exits."""
    app = QApplication(sys.argv)
    Language.arabic = "--arabic" in sys.argv or "--shots" not in sys.argv and QSettings("Abdallah Soliman", "calcsheet").value("language") == "ar"
    window = MainWindow(title, calculators, **look)
    if "--shots" in sys.argv:
        folder = Path(sys.argv[sys.argv.index("--shots") + 1])
        folder.mkdir(parents=True, exist_ok=True)
        window.setAttribute(Qt.WA_DontShowOnScreen)
        window.show()
        window.resize(1320, 700)
        while window.home.draw_next():
            app.processEvents()
        window.grab().save(str(folder / "home.png"))
        window.resize(1320, 840)
        for index, calc in enumerate(calculators):
            window.select(index)
            app.processEvents()
            window.canvas.draw()
            app.processEvents()
            window.grab().save(str(folder / (calc.name.lower().replace(",", "").replace(" ", "-") + ".png")))
        return 0
    window.show()
    return app.exec()
