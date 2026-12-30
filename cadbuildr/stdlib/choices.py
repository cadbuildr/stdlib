"""Refuse a wrong value with the right ones.

A size, a style or a part number that is not in a table is the most common
mistake in a call, so the error has to be enough to fix it::

    from cadbuildr.stdlib.choices import pick

    pick("wheel", "TT 65", WHEELS)
    # UnknownChoice: wheel='TT 65' is not known. Closest: 'TT 65x26'.
    # Valid: 'TT 65x26', 'N20 34x7', 'N20 43x19'
"""

from __future__ import annotations

import difflib
from typing import Any, Iterable, List, Type, TypeVar

__all__ = ["UnknownChoice", "closest", "pick", "unknown_choice"]

T = TypeVar("T")

#: Values written out in full in an error; a longer list is cut.
SHOWN = 24


class UnknownChoice(ValueError, KeyError):
    """A value outside the list an input takes. The message names the closest
    valid values and lists them. (A ``KeyError`` too: these inputs used to
    fail as a missing table key.)"""

    def __str__(self) -> str:  # KeyError would print the repr of the message
        return str(self.args[0]) if self.args else ""


def closest(value: Any, valid: Iterable[Any], n: int = 3) -> List[Any]:
    """The valid values that look most like ``value``, best first."""
    by_text = {str(v).lower(): v for v in valid}
    wanted = str(value).lower()
    near = difflib.get_close_matches(wanted, list(by_text), n=n, cutoff=0.5)
    inside = [t for t in by_text if wanted and wanted in t and t not in near]
    return [by_text[t] for t in (near + inside)[:n]]


def unknown_choice(
    name: str,
    value: Any,
    valid: Iterable[Any],
    error: Type[Exception] = UnknownChoice,
) -> Exception:
    """The error for ``name=value`` when only ``valid`` values work."""
    values = list(valid)
    near = closest(value, values)
    text = f"{name}={value!r} is not known."
    if near:
        text += " Closest: " + ", ".join(repr(v) for v in near) + "."
    text += " Valid: " + ", ".join(repr(v) for v in values[:SHOWN])
    if len(values) > SHOWN:
        text += f" and {len(values) - SHOWN} more"
    return error(text)


def pick(
    name: str,
    value: T,
    valid: Iterable[Any],
    error: Type[Exception] = UnknownChoice,
) -> T:
    """``value`` when it is one of ``valid`` (a table's keys, a tuple), else an
    error that names the closest valid values and lists them. A number and its
    text are the same choice: ``8`` picks ``"8"``, ``"32"`` picks ``32``.

    Args:
        name: the input's name, as the caller wrote it.
        value: what the caller passed.
        valid: the values that work.
        error: the exception type to raise, for a library with its own.
    """
    values = valid if isinstance(valid, (dict, set, frozenset)) else list(valid)
    try:
        known = value in values
    except TypeError:  # unhashable
        known = False
    if known:
        return value
    if isinstance(value, (int, float, str)) and not isinstance(value, bool):
        text = f"{value:g}" if isinstance(value, float) else str(value).strip()
        for v in values:
            if isinstance(v, str) != isinstance(value, str) and str(v) == text:
                return v
    raise unknown_choice(name, value, values, error)
