"""Named errors. Every message says what was wrong and how to fix it."""

from __future__ import annotations

__all__ = [
    "EndMismatch",
    "NonStandardAngle",
    "NonStandardFitting",
    "PipingError",
    "RoutingError",
    "UnknownSchedule",
    "UnknownSize",
]


class PipingError(ValueError):
    """Base of every cadbuildr.stdlib.piping error."""


class UnknownSize(PipingError):
    """A nominal size (NPS / DN / copper size) the table does not list."""


class UnknownSchedule(PipingError):
    """A schedule / wall / type the standard does not give for that size."""


class NonStandardFitting(PipingError):
    """A fitting the standard does not define (e.g. a short-radius 45 elbow,
    a reducing tee whose branch is not in the ASME B16.9 table)."""


class NonStandardAngle(PipingError):
    """A route corner whose angle no standard elbow makes (only 90 and 45)."""


class RoutingError(PipingError):
    """A polyline that cannot be piped (segment shorter than its fittings,
    zero-length segment, reversal)."""


class EndMismatch(PipingError):
    """Two pipe ends that cannot be joined (size, schedule, end type, class)."""
