"""Tests hors réseau de la simulation stop-limite (research/variantes_couts.py)."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

import variantes_couts as vc  # noqa: E402
from sip_1m import simulate_1m  # noqa: E402


def bars(rows):
    return np.array(rows, dtype=float)


def test_stop_market_matches_protocol_simulation():
    rng = np.random.default_rng(0)
    for _ in range(200):
        c = 100 + np.cumsum(rng.normal(0, 0.1, 375))
        o = np.r_[100, c[:-1]] + rng.normal(0, 0.03, 375)
        m = np.c_[o, np.maximum(o, c) + 0.05, np.minimum(o, c) - 0.05, c]
        for side, level in ((1, 100.3), (-1, 99.7)):
            ref = simulate_1m(m, side, level, 2.0, 0.0)
            got = vc.simulate(m, side, level, 2.0, None)
            assert (ref is None) == (got is None)
            if ref:
                assert np.isclose(ref[0], got[0]) and np.isclose(ref[1], got[1])


def test_stop_limit_never_pays_more_than_limit_on_gap():
    # la minute qui déclenche ouvre 1 % au-dessus du niveau : un ordre stop au marché paie 101
    m = bars([[99.5, 99.8, 99.4, 99.7], [101.0, 101.5, 100.9, 101.2], [101.2, 101.3, 100.0, 100.05]] + [[100.05, 100.1, 100.0, 100.05]] * 10)
    market = vc.simulate(m, 1, 100.0, 5.0, None)
    limit = vc.simulate(m, 1, 100.0, 5.0, 0.001)
    assert np.isclose(market[0], 101.0)
    assert np.isclose(limit[0], 100.1)  # exécuté plus tard, au prix limite


def test_stop_limit_unfilled_if_price_never_comes_back():
    m = bars([[99.5, 99.8, 99.4, 99.7]] + [[101.0, 101.5, 100.9, 101.2]] * 20)
    assert vc.simulate(m, 1, 100.0, 5.0, 0.001) is None
    assert vc.simulate(m, 1, 100.0, 5.0, None) is not None


def test_short_side_limit():
    m = bars([[100.5, 100.6, 100.2, 100.3], [99.0, 99.1, 98.5, 98.7]] + [[98.7, 98.8, 98.6, 98.7]] * 10)
    assert vc.simulate(m, -1, 100.0, 5.0, 0.001) is None
    assert np.isclose(vc.simulate(m, -1, 100.0, 5.0, None)[0], 99.0)


def test_measured_costs_from_journal():
    c = vc.measured_costs()
    assert c["entree"] > c["cloture"] > 0
