"""PySide6 desktop interface for any list of Calculators."""
from __future__ import annotations

import html
import sys
from pathlib import Path

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QStackedWidget, QTextBrowser, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .core import Calculator, InputError, to_markdown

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
    canvas.draw()
    w, h = canvas.get_width_height()
    picture = QPixmap.fromImage(QImage(bytes(canvas.buffer_rgba()), w, h, QImage.Format_RGBA8888))
    return picture.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class Home(QScrollArea):
    """The first screen: every tool with a small picture. The pictures are drawn one by one."""

    def __init__(self, title: str, tagline: str, calculators: list[Calculator], open_tool):
        super().__init__(widgetResizable=True)
        self.calculators, self.buttons = calculators, []
        page = QWidget(objectName="panel")
        column = QVBoxLayout(page)
        column.setContentsMargins(40, 32, 40, 32)
        column.setSpacing(6)
        column.addWidget(QLabel(title, objectName="app"))
        column.addWidget(QLabel(tagline, objectName="tagline"))
        column.addSpacing(18)
        grid = QGridLayout()
        grid.setSpacing(16)
        columns = 2 if len(calculators) == 2 else 3 if len(calculators) <= 9 else 5
        self.size_ = QSize(*{2: (430, 270), 3: (290, 185), 5: (150, 96)}[columns])
        for index, calc in enumerate(calculators):
            button = QToolButton(text=calc.name, toolTip=calc.summary, toolButtonStyle=Qt.ToolButtonTextUnderIcon)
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
        self.setStyleSheet(STYLE.replace("#0d6e8c", accent).replace("#0a5a73", accent).replace("#17323f", side).replace("#2b5668", accent))
        self.calculators = calculators
        self.calc: Calculator | None = None
        self.result = None
        self.widgets: dict[str, QWidget] = {}
        self.timer = QTimer(self, singleShot=True, interval=350)
        self.timer.timeout.connect(self.solve)

        self.tree = QTreeWidget(headerHidden=True)
        self.tree.setMinimumWidth(235)
        self.home_item = QTreeWidgetItem(self.tree, ["Home"])
        groups: dict[str, QTreeWidgetItem] = {}
        for index, calc in enumerate(calculators):
            if calc.group not in groups:
                groups[calc.group] = QTreeWidgetItem(self.tree, [calc.group])
                groups[calc.group].setFlags(Qt.ItemIsEnabled)
            QTreeWidgetItem(groups[calc.group], [calc.name]).setData(0, Qt.UserRole, index)
        self.tree.expandAll()
        self.tree.currentItemChanged.connect(self._picked)

        self.title, self.summary, self.error = QLabel(), QLabel(), QLabel()
        for label, name in ((self.title, "title"), (self.summary, "summary"), (self.error, "error")):
            label.setObjectName(name)
            label.setWordWrap(True)
        self.form_scroll = QScrollArea(widgetResizable=True)
        export = QPushButton("Export report")
        export.clicked.connect(self.export)
        middle = QWidget(objectName="panel")
        column = QVBoxLayout(middle)
        column.setContentsMargins(20, 18, 14, 16)
        for widget in (self.title, self.summary, self.form_scroll, self.error, export):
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
        self.home = Home(title, tagline, calculators, self.select)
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
        self.title.setText(calc.name)
        self.summary.setText(calc.summary)
        self.widgets = {}
        page = QWidget(objectName="panel")
        form = QFormLayout(page)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        for f in calc.fields:
            if f.kind == "choice":
                widget = QComboBox()
                widget.addItems(f.choices)
                widget.setCurrentText(f.default)
                widget.currentTextChanged.connect(lambda _: self.timer.start())
            elif f.kind == "text":
                widget = QPlainTextEdit(str(f.default).strip())
                widget.setMinimumHeight(210)
                widget.textChanged.connect(self.timer.start)
            else:
                widget = QLineEdit(f"{f.default:g}")
                widget.textChanged.connect(lambda _: self.timer.start())
            widget.setAccessibleName(f.label)
            self.widgets[f.key] = widget
            form.addRow(f"{f.label} [{f.unit}]" if f.unit else f.label, widget)
        self.form_scroll.setWidget(page)
        self.solve()

    def raw(self) -> dict:
        read = {QComboBox: lambda w: w.currentText(), QPlainTextEdit: lambda w: w.toPlainText(),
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
            self.error.setText(message)
            self.output.setHtml("<p>Correct the input named on the left to see results.</p>")
            self.canvas.draw_idle()
            return
        self.error.clear()
        if self.result.plot:
            self.result.plot(self.figure)
        else:
            self.figure.text(0.5, 0.5, "This calculation has no diagram.", ha="center", color="#4a5d68")
        self.canvas.draw_idle()
        self.output.setHtml(self._html())

    def _html(self) -> str:
        esc = html.escape
        parts = []
        for c in self.result.checks:
            color, word = ("#176b45", "PASS") if c.ok else ("#a32313", "FAIL")
            parts.append(f"<p><b style='color:{color}'>{word}</b> &nbsp;<b>{esc(c.name)}</b>: {esc(c.detail)}</p>")
        parts.append("<table width='100%' cellpadding='6' cellspacing='0'>")
        for i, s in enumerate(self.result.steps):
            shade = "#f3f6f7" if i % 2 == 0 else "#ffffff"
            parts.append(f"<tr bgcolor='{shade}'><td>{esc(s.name)}</td><td style='color:#4a5d68'>{esc(s.formula)}</td>"
                         f"<td align='right'><b>{esc(s.shown())}</b></td></tr>")
        parts.append("</table>")
        parts += [f"<p style='color:#4a5d68'>{esc(n)}</p>" for n in self.result.notes]
        if self.calc.reference:
            parts.append(f"<p style='color:#4a5d68'>Reference: {esc(self.calc.reference)}</p>")
        return "".join(parts)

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
    """Open the app. `--shots DIR` saves the home screen and one picture per calculator, then exits."""
    app = QApplication(sys.argv)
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
