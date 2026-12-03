"""Lengths in book files and the conversion of Python values to Typst."""
from __future__ import annotations

import json
import re

PER_PT = {"pt": 1.0, "in": 72.0, "mm": 72 / 25.4, "cm": 72 / 2.54}
LENGTH = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*(pt|in|mm|cm|em)\s*$")


class Length:
    """A length kept as written ("6in", "1.2em") and, when absolute, in pt."""

    def __init__(self, value: float, unit: str):
        self.value, self.unit = value, unit

    @classmethod
    def parse(cls, raw, what: str = "length") -> "Length":
        if isinstance(raw, Length):
            return raw
        if isinstance(raw, (int, float)) and not isinstance(raw, bool):
            return cls(float(raw), "pt")
        m = LENGTH.match(str(raw))
        if not m:
            raise ValueError(f"{what}: {raw!r} is not a length (use pt, in, mm or cm, e.g. 6in)")
        return cls(float(m.group(1)), m.group(2))

    @property
    def pt(self) -> float:
        if self.unit == "em":
            raise ValueError(f"{self}: an em length has no absolute size")
        return self.value * PER_PT[self.unit]

    @property
    def inches(self) -> float:
        return self.pt / 72

    def __str__(self) -> str:
        return f"{self.value:g}{self.unit}"


class Content:
    """Plain text that becomes a Typst content block: markup characters are
    escaped and each line break is kept."""

    def __init__(self, text: str):
        self.text = text

    def typst(self) -> str:
        out = self.text.strip()
        for ch in "\\#[]$*_@<`~=-+/":
            out = out.replace(ch, "\\" + ch)
        return "[" + out.replace("\n", " \\\n") + "]"


def to_typst(value) -> str:
    """A Python value as a Typst literal. Strings that look like lengths
    ("0.5in", "11pt") become lengths, so theme options can hold sizes."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, Length):
        return str(value)
    if isinstance(value, Content):
        return value.typst()
    if isinstance(value, str):
        return str(Length.parse(value)) if LENGTH.match(value) else json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        if not value:
            return "(:)"
        return "(" + ", ".join(f"{json.dumps(str(k))}: {to_typst(v)}" for k, v in value.items()) + ")"
    if isinstance(value, (list, tuple)):
        return "(" + "".join(f"{to_typst(v)}, " for v in value) + ")"
    raise TypeError(f"cannot pass {type(value).__name__} to Typst: {value!r}")
