"""Tolerance stack-ups: how much a gap varies when every part varies.

::

    # shaft shoulder to circlip, minus what sits between them
    s = stack_up(
        [dimension(20.2, 0.05, name="groove position")],
        [dimension(7, 0.06, name="bearing"), dimension(13, 0.1, name="spacer")],
        minimum=0.0,
    )
    s.nominal, s.worst_case   # 0.2, (-0.01, 0.41)
    s.rss                     # (0.073, 0.327)
    s.ok, s.reject_rate       # False (worst case), 1.1e-06
    s.shares                  # [("spacer", 0.62), ("bearing", 0.22), ...]

``worst_case`` holds for every set of parts inside their limits. ``rss`` (root
sum of squares) is the range nearly all assemblies fall in, and it needs three
things to be true: the dimensions are independent, each process is centred in
its zone, and each zone is ``sigmas`` standard deviations either side (3 by
default, 99.73 % of parts in tolerance, Cp = 1). ``reject_rate`` rests on the
same assumptions. Use the worst case for small batches and for safety.

:func:`simulate` samples the same dimensions through any function, for a gap
that is not a plain sum (angles, wedges, ``max`` of two contacts).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from ._common import StandardsError
from .fits import Tolerance
from .surface import general_tolerance

__all__ = ["Dimension", "Simulation", "StackUp", "dimension", "simulate", "stack_up"]


@dataclass(frozen=True)
class Dimension:
    """A length with its limits (mm): ``nominal + lower .. nominal + upper``."""

    nominal: float
    upper: float
    lower: float
    name: str = ""

    def __post_init__(self) -> None:
        if not all(map(math.isfinite, (self.nominal, self.upper, self.lower))):
            raise StandardsError(f"dimension {self.name!r}: values must be finite")
        if self.upper < self.lower:
            raise StandardsError(
                f"dimension {self.name!r}: upper deviation {self.upper:g} is below"
                f" lower deviation {self.lower:g}"
            )

    @property
    def max(self) -> float:
        return self.nominal + self.upper

    @property
    def min(self) -> float:
        return self.nominal + self.lower

    @property
    def mean(self) -> float:
        """Middle of the zone, where a centred process lands."""
        return self.nominal + (self.upper + self.lower) / 2.0

    @property
    def half_width(self) -> float:
        return (self.upper - self.lower) / 2.0


DimensionLike = Union[Dimension, Tolerance]


def dimension(
    size: Union[float, Tolerance],
    plus_minus: Optional[float] = None,
    *,
    upper: Optional[float] = None,
    lower: Optional[float] = None,
    name: str = "",
    factor: float = 1.0,
) -> Dimension:
    """A toleranced length for :func:`stack_up`.

    ``dimension(20, 0.1)`` is 20 ± 0.1, ``dimension(20, upper=0.2, lower=0)`` is
    20 +0.2/0, and ``dimension(tolerance("H7", 22))`` takes an ISO 286 zone.
    With no tolerance the drawing default ISO 2768-1 medium applies.
    ``factor`` scales size and limits: 0.5 when a diameter counts as a radius.
    """
    if factor <= 0:
        raise StandardsError(f"dimension: factor must be positive, got {factor:g}")
    given = (upper is not None) + (lower is not None)
    if isinstance(size, Tolerance):
        if plus_minus is not None or given:
            raise StandardsError(
                f"dimension: {size.designation} already has limits, give no others"
            )
        nominal, up, low = size.nominal, size.upper, size.lower
        name = name or f"{size.nominal:g} {size.designation}"
    else:
        nominal = float(size)
        if plus_minus is not None and given:
            raise StandardsError(
                "dimension: give plus_minus or upper / lower, not both"
            )
        if given == 1:
            raise StandardsError("dimension: give both upper and lower")
        if given:
            up, low = float(upper), float(lower)  # type: ignore[arg-type]
        else:
            t = general_tolerance(nominal) if plus_minus is None else float(plus_minus)
            if t < 0:
                raise StandardsError(f"dimension: plus_minus is negative ({t:g})")
            up, low = t, -t
        name = name or f"{nominal:g}"
    return Dimension(nominal * factor, up * factor, low * factor, name)


def _as_dimension(value: DimensionLike) -> Dimension:
    if isinstance(value, Dimension):
        return value
    if isinstance(value, Tolerance):
        return dimension(value)
    raise StandardsError(
        f"stack-up: {value!r} has no tolerance; write dimension({value!r}) for"
        " ISO 2768-1 medium or dimension(size, plus_minus)"
    )


def _normal_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _check_limits(minimum: Optional[float], maximum: Optional[float]) -> None:
    if minimum is not None and maximum is not None and minimum > maximum:
        raise StandardsError(
            f"stack-up: minimum {minimum:g} is above maximum {maximum:g}"
        )


@dataclass(frozen=True)
class StackUp:
    """The gap ``sum(adds) - sum(subtracts)`` and how far it varies (mm)."""

    adds: Tuple[Dimension, ...]
    subtracts: Tuple[Dimension, ...]
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    sigmas: float = 3.0

    @property
    def dimensions(self) -> Tuple[Dimension, ...]:
        return self.adds + self.subtracts

    @property
    def nominal(self) -> float:
        return _tidy(
            sum(d.nominal for d in self.adds) - sum(d.nominal for d in self.subtracts)
        )

    @property
    def mean(self) -> float:
        """Gap with every dimension in the middle of its zone. It differs from
        ``nominal`` when a zone is one-sided (H7, 20 +0.2/0)."""
        return _tidy(
            sum(d.mean for d in self.adds) - sum(d.mean for d in self.subtracts)
        )

    @property
    def worst_case(self) -> Tuple[float, float]:
        """``(min, max)`` with every part at its worst limit."""
        half = sum(d.half_width for d in self.dimensions)
        return _tidy(self.mean - half), _tidy(self.mean + half)

    @property
    def sigma(self) -> float:
        """Standard deviation of the gap."""
        return math.sqrt(sum(d.half_width**2 for d in self.dimensions)) / self.sigmas

    @property
    def rss(self) -> Tuple[float, float]:
        """``(min, max)`` at ``sigmas`` standard deviations of the gap."""
        half = self.sigmas * self.sigma
        return _tidy(self.mean - half), _tidy(self.mean + half)

    @property
    def ok(self) -> bool:
        """The worst case stays between ``minimum`` and ``maximum``."""
        return self._within(self.worst_case)

    @property
    def ok_rss(self) -> bool:
        """The RSS range stays between ``minimum`` and ``maximum``."""
        return self._within(self.rss)

    def _within(self, span: Tuple[float, float]) -> bool:
        low, high = span
        return (self.minimum is None or low >= self.minimum) and (
            self.maximum is None or high <= self.maximum
        )

    @property
    def reject_rate(self) -> float:
        """Expected share of assemblies outside ``minimum`` .. ``maximum``."""
        if self.sigma == 0:
            return 0.0 if self._within((self.mean, self.mean)) else 1.0
        rate = 0.0
        if self.minimum is not None:
            rate += _normal_cdf((self.minimum - self.mean) / self.sigma)
        if self.maximum is not None:
            rate += _normal_cdf((self.mean - self.maximum) / self.sigma)
        return min(1.0, rate)

    @property
    def shares(self) -> List[Tuple[str, float]]:
        """Share of the variance per dimension, largest first: what to tighten."""
        total = sum(d.half_width**2 for d in self.dimensions)
        rows = [
            (d.name, d.half_width**2 / total if total else 0.0) for d in self.dimensions
        ]
        return sorted(rows, key=lambda r: -r[1])

    def __str__(self) -> str:
        (w0, w1), (r0, r1) = self.worst_case, self.rss
        out = (
            f"gap {self.nominal:.3f} mm: worst case {w0:.3f}..{w1:.3f},"
            f" RSS {r0:.3f}..{r1:.3f}"
        )
        if self.minimum is not None or self.maximum is not None:
            low = "" if self.minimum is None else f"{self.minimum:g}"
            high = "" if self.maximum is None else f"{self.maximum:g}"
            state = "ok" if self.ok else "ok by RSS only" if self.ok_rss else "fails"
            out += f"; allowed {low}..{high}: {state}, {100 * self.reject_rate:.2g} % rejected"
        return out


def _tidy(value: float) -> float:
    return round(value, 9) + 0.0  # no 0.30000000000000004, no -0.0


def stack_up(
    adds: Sequence[DimensionLike],
    subtracts: Sequence[DimensionLike] = (),
    *,
    minimum: Optional[float] = None,
    maximum: Optional[float] = None,
    sigmas: float = 3.0,
) -> StackUp:
    """The gap left when ``subtracts`` are taken from ``adds``.

    Walk the loop from one side of the gap to the other: lengths that open the
    gap go in ``adds``, lengths that close it in ``subtracts``. ``minimum`` and
    ``maximum`` are the gap the design allows."""
    if not adds and not subtracts:
        raise StandardsError("stack_up: no dimensions given")
    if sigmas <= 0:
        raise StandardsError(f"stack_up: sigmas must be positive, got {sigmas:g}")
    _check_limits(minimum, maximum)
    return StackUp(
        tuple(_as_dimension(d) for d in adds),
        tuple(_as_dimension(d) for d in subtracts),
        minimum,
        maximum,
        sigmas,
    )


@dataclass(frozen=True)
class Simulation:
    """Sampled results of :func:`simulate`."""

    samples: int
    mean: float
    sigma: float
    min: float
    max: float
    rejected: int

    @property
    def reject_rate(self) -> float:
        return self.rejected / self.samples

    @property
    def reject_rate_max(self) -> float:
        """Upper bound of the reject rate at 95 % confidence (Wilson, one-sided).
        Zero rejects in 1000 samples only shows a rate below about 0.3 %."""
        z, n, p = 1.6448536, self.samples, self.reject_rate
        centre = p + z * z / (2 * n)
        spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        return min(1.0, (centre + spread) / (1 + z * z / n))


def simulate(
    gap: Callable[..., float],
    dimensions: Mapping[str, DimensionLike],
    *,
    minimum: Optional[float] = None,
    maximum: Optional[float] = None,
    samples: int = 10_000,
    sigmas: float = 3.0,
    seed: int = 0,
) -> Simulation:
    """Monte Carlo of ``gap(**sizes)``, each size normal and centred in its zone.

    Sizes outside their limits are drawn again, as inspection would reject
    them. The same ``seed`` gives the same result."""
    if samples < 2:
        raise StandardsError(f"simulate: needs at least 2 samples, got {samples}")
    if sigmas <= 0:
        raise StandardsError(f"simulate: sigmas must be positive, got {sigmas:g}")
    if not dimensions:
        raise StandardsError("simulate: no dimensions given")
    _check_limits(minimum, maximum)
    dims = {name: _as_dimension(d) for name, d in dimensions.items()}
    rng = random.Random(seed)

    def draw(d: Dimension) -> float:
        while True:
            z = rng.gauss(0.0, 1.0 / sigmas)
            if abs(z) <= 1.0:
                return d.mean + z * d.half_width

    values: List[float] = []
    for _ in range(samples):
        sizes: Dict[str, float] = {name: draw(d) for name, d in dims.items()}
        value = float(gap(**sizes))
        if not math.isfinite(value):
            raise StandardsError(f"simulate: gap is {value} for {sizes}")
        values.append(value)
    mean = math.fsum(values) / samples
    variance = math.fsum((v - mean) ** 2 for v in values) / (samples - 1)
    rejected = sum(
        (minimum is not None and v < minimum) or (maximum is not None and v > maximum)
        for v in values
    )
    return Simulation(
        samples, mean, math.sqrt(variance), min(values), max(values), rejected
    )
