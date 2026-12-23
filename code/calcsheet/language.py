"""English and Arabic. The app is written in English. In Arabic every text is looked up in arabic.py, next to app.py.

What is not in the list stays as it is, for example formulas and names.
"""
from __future__ import annotations

import re

WORDS: dict[str, str] = {
    "Home": "الرئيسية", "Export report": "احفظ التقرير", "Save": "حفظ", "Open": "فتح", "This file is not a saved case of this app.": "هذا الملف ليس حالة محفوظة من هذا التطبيق.", "Reference": "المرجع", "PASS": "ناجح", "FAIL": "غير ناجح", "unlimited": "غير محدود", "no damage": "بلا ضرر", "cycles": "دورة", "hours": "ساعة", "steps": "خطوة",
    "Correct the input named on the left to see results.": "صحّح القيمة المذكورة لترى النتائج.", "These inputs have no finite solution.": "لا يوجد حل محدود لهذه القيم.", "This calculation has no diagram.": "لا يوجد رسم لهذا الحساب.",
    "Material": "المادة", "Mass": "الكتلة", "Length": "الطول", "Step": "الخطوة", "Limit": "الحد", "Time [s]": "الزمن [s]", "Position [m]": "الموضع [m]",
}
RULES: list[tuple[str, object]] = [
    (r"(.+) must be greater than (\S+) ?(.*?)\.?", lambda m, t: f"{t(m[1])}: يجب أن تكون أكبر من {m[2]} {m[3]}"), (r"(.+) must be at least (\S+) ?(.*?)\.?", lambda m, t: f"{t(m[1])}: يجب ألا تقل عن {m[2]} {m[3]}"), (r"(.+) must be at most (\S+) ?(.*?)\.?", lambda m, t: f"{t(m[1])}: يجب ألا تزيد على {m[2]} {m[3]}"),
    (r"(.+): '(.*)' is not a number\.?", lambda m, t: f"{t(m[1])}: ‏«{m[2]}» ليس رقمًا."), (r"(.+): enter a finite number\.?", lambda m, t: f"{t(m[1])}: أدخل رقمًا محدودًا."), (r"(.+) \[(.+)\]", lambda m, t: f"{t(m[1])} [{m[2]}]"),
]


class Language:
    arabic = False
    missing: set[str] = set()


def find(text: str) -> str | None:
    if text in WORDS:
        return WORDS[text]
    for pattern, make in RULES:
        if m := re.fullmatch(pattern, text, re.S):
            return make(m, lambda part: find(part) or part)
    return None


def tr(text: str) -> str:
    """The Arabic text when the app is in Arabic, or the same text."""
    if not Language.arabic or not re.search(r"[A-Za-z]{2}", text or ""):
        return text
    found = find(text)
    if found is None:
        Language.missing.add(text)
    return found or text


def tr_figure(figure) -> None:
    """Change the words in a picture. Matplotlib 3.11 and newer can write Arabic."""
    if not Language.arabic:
        return
    from matplotlib.text import Text
    for axes in figure.axes:                                # names on an axis are made again with every drawing, so they are set
        for axis in (axes.xaxis, axes.yaxis):
            places = axis.get_ticklocs()
            names = axis.get_major_formatter().format_ticks(places)
            if any(tr(n) != n for n in names if "math" not in n):
                axis.set_ticks(places, [tr(n) for n in names], fontfamily=["Segoe UI", "Tahoma", "DejaVu Sans"])
    for t in figure.findobj(Text):
        old = t.get_text()
        if (new := tr(old)) != old:
            t.set_text(new)
            t.set_fontfamily(["Segoe UI", "Tahoma", "DejaVu Sans"])
