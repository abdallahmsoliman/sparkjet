"""A small calculation-sheet engine: typed inputs in, worked steps and checks out."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable


class InputError(ValueError):
    """An input the user can fix. The message is shown in the interface."""


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    unit: str = ""
    default: Any = 0.0
    minimum: float | None = None
    above: float | None = None      # value must be strictly greater than this
    maximum: float | None = None
    choices: tuple[str, ...] = ()
    kind: str = "number"            # number | choice | text

    def parse(self, raw: Any) -> Any:
        if self.kind == "text":
            return str(raw)
        if self.kind == "choice":
            if raw not in self.choices:
                raise InputError(f"{self.label}: choose one of {', '.join(self.choices)}.")
            return raw
        try:
            value = float(str(raw).strip().replace(",", "."))
        except ValueError:
            raise InputError(f"{self.label}: '{raw}' is not a number.") from None
        if not math.isfinite(value):
            raise InputError(f"{self.label}: enter a finite number.")
        if self.above is not None and value <= self.above:
            raise InputError(f"{self.label} must be greater than {self.above:g} {self.unit}".strip() + ".")
        if self.minimum is not None and value < self.minimum:
            raise InputError(f"{self.label} must be at least {self.minimum:g} {self.unit}".strip() + ".")
        if self.maximum is not None and value > self.maximum:
            raise InputError(f"{self.label} must be at most {self.maximum:g} {self.unit}".strip() + ".")
        return value


@dataclass(frozen=True)
class Step:
    name: str
    formula: str
    value: float | str
    unit: str = ""

    def shown(self) -> str:
        text = self.value if isinstance(self.value, str) else f"{self.value:.5g}"
        return f"{text} {self.unit}".strip()


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


@dataclass
class Result:
    steps: list[Step] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    plot: Callable[[Any], None] | None = None   # receives a matplotlib Figure
    data: dict[str, Any] = field(default_factory=dict)

    def step(self, name: str, formula: str, value: float | str, unit: str = "") -> None:
        self.steps.append(Step(name, formula, value, unit))

    def check(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append(Check(name, bool(ok), detail))


@dataclass(frozen=True)
class Calculator:
    name: str
    group: str
    summary: str
    fields: tuple[Field, ...]
    solve: Callable[..., Result]
    reference: str = ""
    examples: tuple[tuple[str, dict[str, Any]], ...] = ()    # a name, and the inputs that are not the normal ones

    def run(self, **raw: Any) -> Result:
        known = {f.key for f in self.fields}
        unknown = set(raw) - known
        if unknown:
            raise InputError(f"Unknown input: {', '.join(sorted(unknown))}.")
        return self.solve(**{f.key: f.parse(raw.get(f.key, f.default)) for f in self.fields})


def to_markdown(calc: Calculator, raw: dict[str, Any], result: Result) -> str:
    """Export a calculation as a report that can be handed in or reviewed."""
    out = [f"# {calc.name}", "", calc.summary, "", "## Inputs", "", "| Input | Value |", "|---|---|"]
    for f in calc.fields:
        value = raw.get(f.key, f.default)
        if f.kind == "text":
            value = "<br>".join(str(value).strip().splitlines())
        out.append(f"| {f.label} | {value} {f.unit} |")
    out += ["", "## Calculation", "", "| Quantity | Formula | Result |", "|---|---|---|"]
    out += [f"| {s.name} | {s.formula.replace('|', chr(92) + '|')} | {s.shown()} |" for s in result.steps]
    if result.checks:
        out += ["", "## Checks", ""]
        out += [f"- **{'PASS' if c.ok else 'FAIL'}** {c.name}: {c.detail}" for c in result.checks]
    if result.notes:
        out += ["", "## Assumptions and notes", ""] + [f"- {n}" for n in result.notes]
    if calc.reference:
        out += ["", f"Reference: {calc.reference}"]
    out += ["", "_Educational tool. Not a substitute for a design code or a qualified engineer._", ""]
    return "\n".join(out)
