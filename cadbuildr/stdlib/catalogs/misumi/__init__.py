"""Misumi catalog: configurable part numbers parsed, not listed.

Misumi part numbers are a grammar (``Type`` + ``D`` + ``-`` + ``L``): a
``PSFJ8-150`` is a straight linear shaft, 8 mm diameter, 150 mm long. The
catalog stores the grammar (:func:`parse_linear_shaft`), never a SKU list,
and :func:`cadbuildr.stdlib.catalogs.lookup` accepts any number the grammar admits.
Data policy: ``LICENSING.md`` here.
"""

from .shafts import (
    LINEAR_SHAFT_D,
    LINEAR_SHAFT_TYPES,
    MisumiLinearShaft,
    parse_linear_shaft,
)

__all__ = [
    "LINEAR_SHAFT_D",
    "LINEAR_SHAFT_TYPES",
    "MisumiLinearShaft",
    "parse_linear_shaft",
]
