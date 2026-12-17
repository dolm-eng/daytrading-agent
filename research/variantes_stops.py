r"""Amendement n°3 : largeur du stop (0,10 à 0,50 x ATR, ou aucun stop).

    venv\Scripts\python research\variantes_stops.py dev
    venv\Scripts\python research\variantes_stops.py holdout

Entrée stop-limite 0,10 % (version live), top 20, coûts mesurés en paper.
Règles fixées AVANT les résultats : voir PROTOCOLE_STOCKS_IN_PLAY.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import common
from sip_1m import CACHE1, NY, picks_for
from variantes_couts import LIMIT_BASE_BPS, measured_costs

HERE = Path(__file__).resolve().parent
STOPS = (0.10, 0.20, 0.35, 0.50, None)   # None = pas de stop, sortie 15h50
LIMIT_OFFSET = 0.0010
TOP_N = 20
RISK = 0.005


def simulate(m: np.ndarray, side: int, level: float, atr: float, stop_atr: float | None,
             limit_offset: float = LIMIT_OFFSET):
    """Comme variantes_couts.simulate (entrée stop-limite), avec un stop de
    largeur `stop_atr` x ATR, ou aucun stop. -> (entrée, sortie, type) ou None."""
    limit = level * (1 + side * limit_offset)
    triggered = False
    for k in range(len(m)):
        o, h, l, c = m[k]
        if not triggered:
            if not ((side == 1 and h >= level) or (side == -1 and l <= level)):
                continue
            triggered = True
            gap = side * o >= side * level
            if not gap:
                fill, gap_rule = level, False
            elif side * o <= side * limit:
                fill, gap_rule = o, True
            elif (side == 1 and l <= limit) or (side == -1 and h >= limit):
                fill, gap_rule = limit, False
            else:
                continue
        else:
            if side * o <= side * limit:
                fill, gap_rule = o, True
            elif (side == 1 and l <= limit) or (side == -1 and h >= limit):
                fill, gap_rule = limit, False
            else:
                continue
        if stop_atr is None:
            return fill, m[-1, 3], "cloture"
        stop = fill - side * stop_atr * atr
        hit = (side * (l if side == 1 else h) <= side * stop) if gap_rule else (side * c <= side * stop)
        if hit:
            return fill, stop, "stop"
        for j in range(k + 1, len(m)):
            oj, hj, lj, _ = m[j]
            if side * oj <= side * stop:
                return fill, oj, "stop"
            if (side == 1 and lj <= stop) or (side == -1 and hj >= stop):
                return fill, stop, "stop"
        return fill, m[-1, 3], "cloture"
    return None


def run(name: str, costs: dict[str, float]) -> pd.DataFrame:
    picks = picks_for(name).copy()
    picks["rank"] = picks.groupby(level=0)["relvol"].rank(ascending=False, method="first")
    picks = picks[picks["rank"] <= TOP_N]
    rows, missing = [], 0
    for day, grp in picks.groupby(level=0):
        f = CACHE1 / f"{day:%Y-%m-%d}.pkl"
        if not f.exists():
            missing += len(grp)
            continue
        bars = pd.read_pickle(f)
        for _, r in grp.iterrows():
            try:
                b = bars.xs(r["symbol"], level=0).tz_convert(NY)
            except KeyError:
                missing += 1
                continue
            t = b.index.strftime("%H:%M")
            m = b[(t >= "09:35") & (t <= "15:49")][["Open", "High", "Low", "Close"]].to_numpy(np.float64)
            if len(m) < 300:
                missing += 1
                continue
            side = 1 if r["f_close"] > r["f_open"] else -1
            level = r["f_high"] if side == 1 else r["f_low"]
            for s in STOPS:
                res = simulate(m, side, level, r["atr"], s)
                if res is None:
                    continue
                fill, exit_, kind = res
                for scen in ("mesuré", "1 bp", "3 bp"):
                    if scen == "mesuré":
                        c_in = LIMIT_BASE_BPS / 1e4
                        c_out = costs["stop"] if kind == "stop" else costs["cloture"]
                    else:
                        c_in = c_out = float(scen.split()[0]) / 1e4
                    entry = fill * (1 + side * c_in)
                    move = side * (exit_ * (1 - side * c_out) - entry)
                    cap = 1 / (TOP_N * entry)
                    w = cap if s is None else min(RISK / (s * r["atr"]), cap)
                    rows.append({"date": day, "stop": "aucun" if s is None else f"{s:.2f} ATR",
                                 "scen": scen, "ret": w * move, "kind": kind})
    print(f"candidats sans données 1 min exploitables : {missing}")
    return pd.DataFrame(rows)


def report(t: pd.DataFrame, label: str) -> pd.DataFrame:
    days = pd.Index(sorted(t["date"].unique()))
    out = []
    for (stop, scen), g in t.groupby(["stop", "scen"], sort=False):
        daily = g.groupby("date")["ret"].sum().reindex(days, fill_value=0.0)
        row = common.stats(daily, f"{label} | stop {stop} | coûts {scen}")
        row["trades"] = len(g)
        row["sorties stop"] = (g["kind"] == "stop").mean()
        out.append(row)
    df = pd.DataFrame(out).set_index("strat")
    fmt = df[["trades", "sorties stop", "CAGR", "sharpe", "maxDD", "jours+"]].copy()
    for c in ("sorties stop", "CAGR", "maxDD", "jours+"):
        fmt[c] = df[c].map(lambda v: f"{v:+.1%}" if c == "CAGR" else f"{v:.1%}")
    fmt["sharpe"] = df["sharpe"].map(lambda v: f"{v:.2f}")
    pd.set_option("display.width", 250)
    print(fmt.to_string(), flush=True)
    return df


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "dev"
    costs = measured_costs()
    print("Coûts mesurés en paper (bp) :", {k: round(v * 1e4, 2) for k, v in costs.items()}, flush=True)
    t = run(name, costs)
    report(t, name.upper()).to_csv(HERE / f"variantes_stops_{name}.csv")


if __name__ == "__main__":
    main()
