"""Nominal sizes: NPS designations, their aliases and the inch-to-mm factor."""

from __future__ import annotations

from typing import Any, Dict, List

from ..errors import UnknownSize

IN = 25.4  # mm per inch (exact)

# NPS designations in ascending order, as ASME B36.10M writes them.
NPS: List[str] = [
    "1/8", "1/4", "3/8", "1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2",
    "3", "3-1/2", "4", "5", "6", "8", "10", "12", "14", "16", "18", "20", "24",
]  # fmt: skip

# NPS -> DN (ISO 6708 / ASME B36.10M Table 1 "DN" column).
DN_OF_NPS: Dict[str, int] = {
    "1/8": 6, "1/4": 8, "3/8": 10, "1/2": 15, "3/4": 20, "1": 25, "1-1/4": 32,
    "1-1/2": 40, "2": 50, "2-1/2": 65, "3": 80, "3-1/2": 90, "4": 100, "5": 125,
    "6": 150, "8": 200, "10": 250, "12": 300, "14": 350, "16": 400, "18": 450,
    "20": 500, "24": 600,
}  # fmt: skip


def nps_value(nps: str) -> float:
    """'1-1/2' -> 1.5 (inches, nominal)."""
    whole, _, frac = nps.partition("-")
    if "/" in whole:
        whole, frac = "0", whole
    value = float(whole)
    if frac:
        num, den = frac.split("/")
        value += float(num) / float(den)
    return value


_BY_VALUE = {nps_value(n): n for n in NPS}


def canonical_nps(size: Any, *, table: Any = None, owner: str = "piping") -> str:
    """Normalise an NPS designation: ``'1 1/2'``, ``'1.5'``, ``1.5``, ``'1½'``,
    ``'NPS 1-1/2'`` and ``'DN40'`` all give ``'1-1/2'``. ``table`` (a dict
    keyed by NPS) restricts the sizes accepted; :class:`UnknownSize` names the
    choices otherwise."""
    text = str(size).strip().upper().replace("NPS", "").strip()
    for frac, rep in (
        ("½", " 1/2"),
        ("¼", " 1/4"),
        ("¾", " 3/4"),
        ("⅛", " 1/8"),
        ("⅜", " 3/8"),
    ):
        text = text.replace(frac, rep)
    text = text.strip()
    key = None
    if text.startswith("DN"):
        dn = int(float(text[2:]))
        key = next((n for n, d in DN_OF_NPS.items() if d == dn), None)
    elif text in NPS:
        key = text
    else:
        parts = text.replace("-", " ").split()
        try:
            value = 0.0
            for p in parts:
                if "/" in p:
                    a, b = p.split("/")
                    value += float(a) / float(b)
                else:
                    value += float(p)
            key = _BY_VALUE.get(round(value, 4))
        except (ValueError, ZeroDivisionError):
            key = None
    choices = list(table) if table is not None else NPS
    if key is None or key not in choices:
        raise UnknownSize(
            f"{owner}: no size {size!r}; choose from {', '.join(map(str, choices))}"
        )
    return key
