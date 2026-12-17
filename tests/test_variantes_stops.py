"""Tests hors réseau de research/variantes_stops.py."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

import variantes_couts as vc  # noqa: E402
import variantes_stops as vs  # noqa: E402


def test_same_as_stop_limit_simulation_for_protocol_stop():
    rng = np.random.default_rng(2)
    for _ in range(200):
        c = 100 + np.cumsum(rng.normal(0, 0.1, 375))
        o = np.r_[100, c[:-1]] + rng.normal(0, 0.03, 375)
        m = np.c_[o, np.maximum(o, c) + 0.05, np.minimum(o, c) - 0.05, c]
        for side, level in ((1, 100.3), (-1, 99.7)):
            a = vc.simulate(m, side, level, 2.0, 0.001)
            b = vs.simulate(m, side, level, 2.0, 0.10)
            assert (a is None) == (b is None)
            if a:
                assert np.allclose(a[:2], b[:2]) and a[2] == b[2]


def test_no_stop_exits_at_close_only():
    m = np.array([[99.5, 99.8, 99.4, 99.7], [100.0, 100.2, 99.9, 100.1]] + [[90, 91, 89, 90]] * 5 + [[95, 96, 94, 95.5]])
    assert vs.simulate(m, 1, 100.0, 5.0, None) == (100.0, 95.5, "cloture")
    assert vs.simulate(m, 1, 100.0, 5.0, 0.10)[2] == "stop"


def test_wider_stop_survives_small_dip():
    m = np.array([[99.5, 99.8, 99.4, 99.7], [100.0, 100.2, 99.9, 100.1], [100.1, 100.1, 99.6, 99.7]] + [[100.5, 101, 100.4, 100.9]] * 5)
    assert vs.simulate(m, 1, 100.0, 2.0, 0.10)[2] == "stop"      # stop à 99,80
    assert vs.simulate(m, 1, 100.0, 2.0, 0.50)[2] == "cloture"   # stop à 99,00
