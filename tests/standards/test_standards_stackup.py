"""Tolerance stack-ups against hand calculations."""

import math

import pytest

from cadbuildr.stdlib.standards import (
    StandardsError,
    dimension,
    fit,
    simulate,
    stack_up,
    tolerance,
)


def bearing_stack(**limits):
    return stack_up(
        [dimension(20.2, 0.05, name="groove position")],
        [dimension(7, 0.06, name="bearing"), dimension(13, 0.1, name="spacer")],
        **limits,
    )


def test_worst_case_and_rss_by_hand():
    s = bearing_stack(minimum=0.0)
    assert s.nominal == 0.2 and s.mean == 0.2
    assert s.worst_case == (-0.01, 0.41)
    half = math.sqrt(0.05**2 + 0.06**2 + 0.1**2)
    assert s.rss == pytest.approx((0.2 - half, 0.2 + half))
    assert not s.ok and s.ok_rss
    # 0.2 mm is 4.73 standard deviations: normal tail 1.1e-6
    assert s.reject_rate == pytest.approx(1.1e-6, rel=0.05)
    assert [n for n, _ in s.shares] == ["spacer", "bearing", "groove position"]
    assert s.shares[0][1] == pytest.approx(0.01 / 0.0161)
    assert "ok by RSS only" in str(s)


def test_one_sided_zones_shift_the_mean():
    s = stack_up([dimension(20, upper=0.2, lower=0)], [dimension(19.9, 0.05)])
    assert s.nominal == 0.1 and s.mean == 0.2
    assert s.worst_case == (0.05, 0.35)


def test_a_fit_is_a_two_link_stack():
    f = fit("H7/g6", 10)
    s = stack_up([f.hole], [f.shaft])
    assert s.worst_case == (f.min_clearance, f.max_clearance)
    radial = stack_up([dimension(f.hole, factor=0.5)], [dimension(f.shaft, factor=0.5)])
    assert radial.worst_case == pytest.approx([v / 2 for v in s.worst_case])


def test_default_tolerance_is_iso_2768_medium():
    d = dimension(45)
    assert (d.upper, d.lower) == (0.3, -0.3)


def test_exact_dimensions_have_no_spread():
    s = stack_up([dimension(5, 0)], [dimension(5, 0)], minimum=0, maximum=0)
    assert s.ok and s.reject_rate == 0 and s.shares[0][1] == 0
    assert stack_up([dimension(5, 0)], minimum=6).reject_rate == 1


def test_simulation_agrees_with_rss_on_a_plain_sum():
    s = bearing_stack(minimum=0.1)
    sim = simulate(
        lambda groove, bearing, spacer: groove - bearing - spacer,
        dict(zip(("groove", "bearing", "spacer"), s.dimensions)),
        minimum=0.1,
        samples=20_000,
    )
    assert sim.mean == pytest.approx(s.mean, abs=0.001)
    assert sim.sigma == pytest.approx(s.sigma, rel=0.03)  # sizes stop at the limits
    assert sim.reject_rate == pytest.approx(s.reject_rate, abs=0.002)
    assert s.worst_case[0] <= sim.min and sim.max <= s.worst_case[1]


def test_simulation_of_a_gap_that_is_not_a_sum():
    # a shim rests on the taller of two equal posts: the mean height is above 10
    posts = {"a": dimension(10, 0.3), "b": dimension(10, 0.3)}
    sim = simulate(lambda a, b: max(a, b), posts, samples=20_000)
    assert sim.mean == pytest.approx(10 + 0.1 / math.sqrt(math.pi), abs=0.002)
    assert sim == simulate(lambda a, b: max(a, b), posts, samples=20_000)


def test_no_rejects_is_not_a_zero_rate():
    sim = simulate(lambda a: a, {"a": dimension(1, 0.1)}, minimum=0, samples=1000)
    assert sim.reject_rate == 0 and 0.002 < sim.reject_rate_max < 0.004


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda: stack_up([]), "no dimensions"),
        (lambda: stack_up([20.0]), "has no tolerance"),
        (lambda: stack_up([dimension(1, 0)], minimum=2, maximum=1), "is above"),
        (lambda: dimension(5, -0.1), "negative"),
        (lambda: dimension(5, upper=0.1), "both upper and lower"),
        (lambda: dimension(5, 0.1, upper=0.1, lower=0), "not both"),
        (lambda: dimension(5, upper=-0.1, lower=0.1), "below"),
        (lambda: dimension(tolerance("H7", 10), 0.1), "already has limits"),
        (lambda: dimension(float("nan"), 0.1), "finite"),
        (
            lambda: simulate(lambda a: 0, {"a": dimension(1, 0)}, samples=1),
            "at least 2",
        ),
        (lambda: simulate(lambda: 0, {}), "no dimensions"),
    ],
)
def test_mistakes_are_explained(call, message):
    with pytest.raises(StandardsError, match=message):
        call()
