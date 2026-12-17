r"""Amendement n°2 : 5 actions au lieu de 20 + entrées par ordre stop-limite.

    venv\Scripts\python research\variantes_couts.py dev
    venv\Scripts\python research\variantes_couts.py holdout   # pour info : HOLDOUT déjà consommé

Réutilise la sélection et les bougies 1 min déjà en cache (sip_1m.py).
Règles et grille fixées AVANT les résultats : voir PROTOCOLE_STOCKS_IN_PLAY.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import common
from sip_1m import CACHE1, NY, picks_for
from stocks_in_play import STOP_ATR

HERE = Path(__file__).resolve().parent
JOURNAL = HERE.parent / "journal" / "executions.csv"
TOP_NS = (20, 5)
LIMIT_OFFSETS = (None, 0.0005, 0.0010, 0.0025)   # None = ordre stop au marché (protocole)
RISK = 0.005
LIMIT_BASE_BPS = 1.0


def measured_costs(path: Path = JOURNAL) -> dict[str, float]:
    """Coûts moyens (en fraction) mesurés en paper trading, par type d'exécution."""
    e = pd.read_csv(path)
    m = e.groupby("type")["cout_bp"].mean()
    return {"entree": m["entree"] / 1e4, "stop": m["stop"] / 1e4, "cloture": max(m["cloture"], 1.0) / 1e4}


def _run_after_fill(m, k, side, fill, stop, gap_rule):
    """Suit la position à partir de la minute k. Renvoie (prix de sortie brut, type de sortie)."""
    o, h, l, c = m[k]
    hit = (side * (l if side == 1 else h) <= side * stop) if gap_rule else (side * c <= side * stop)
    if hit:
        return stop, "stop"
    for j in range(k + 1, len(m)):
        oj, hj, lj, _ = m[j]
        if side * oj <= side * stop:
            return oj, "stop"
        if (side == 1 and lj <= stop) or (side == -1 and hj >= stop):
            return stop, "stop"
    return m[-1, 3], "cloture"


def simulate(m: np.ndarray, side: int, level: float, atr: float, limit_offset: float | None):
    """m : minutes 9h35 -> 15h49 [O,H,L,C].

    Renvoie (prix d'entrée brut, prix de sortie brut, type de sortie) ou None
    si l'ordre n'est jamais exécuté. Avec limit_offset=None : même règle que
    sip_1m.simulate_1m (ordre stop au marché)."""
    limit = None if limit_offset is None else level * (1 + side * limit_offset)
    triggered = False
    for k in range(len(m)):
        o, h, l, c = m[k]
        if not triggered:
            if not ((side == 1 and h >= level) or (side == -1 and l <= level)):
                continue
            triggered = True
            gap = side * o >= side * level
            if not gap:  # niveau franchi pendant la minute : exécution au niveau
                fill, gap_rule = level, False
            elif limit is None or side * o <= side * limit:
                fill, gap_rule = o, True
            elif (side == 1 and l <= limit) or (side == -1 and h >= limit):
                fill, gap_rule = limit, False
            else:
                continue
        else:  # déclenché mais pas encore exécuté (seulement en stop-limite)
            if side * o <= side * limit:
                fill, gap_rule = o, True
            elif (side == 1 and l <= limit) or (side == -1 and h >= limit):
                fill, gap_rule = limit, False
            else:
                continue
        stop = fill - side * STOP_ATR * atr
        exit_, kind = _run_after_fill(m, k, side, fill, stop, gap_rule)
        return fill, exit_, kind
    return None


def run(name: str) -> pd.DataFrame:
    picks = picks_for(name).copy()
    picks["rank"] = picks.groupby(level=0)["relvol"].rank(ascending=False, method="first")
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
            for off in LIMIT_OFFSETS:
                res = simulate(m, side, level, r["atr"], off)
                rows.append({"date": day, "symbol": r["symbol"], "rank": r["rank"], "side": side,
                             "level": level, "atr": r["atr"], "offset": off,
                             "fill": None if res is None else res[0],
                             "exit": None if res is None else res[1],
                             "kind": None if res is None else res[2]})
    print(f"candidats sans données 1 min exploitables : {missing}")
    return pd.DataFrame(rows)


def returns(t: pd.DataFrame, top_n: int, scenario: str, costs: dict[str, float]) -> pd.DataFrame:
    """Ajoute le rendement (fraction du capital) de chaque trade pour un scénario de coûts."""
    t = t[(t["rank"] <= top_n) & t["fill"].notna()].copy()
    if scenario == "mesuré":
        c_in = np.where(t["offset"].isna(), costs["entree"], LIMIT_BASE_BPS / 1e4)
        c_out = np.where(t["kind"] == "stop", costs["stop"], costs["cloture"])
    else:
        c_in = c_out = float(scenario.split()[0]) / 1e4
    entry = t["fill"] * (1 + t["side"] * c_in)
    exit_ = t["exit"] * (1 - t["side"] * c_out)
    move = t["side"] * (exit_ - entry)
    w = np.minimum(RISK / (STOP_ATR * t["atr"]), 1 / (top_n * entry))
    t["ret"] = w * move
    t["R"] = move / (STOP_ATR * t["atr"])
    return t


def report(trades: pd.DataFrame, label: str, costs: dict[str, float]):
    days = pd.Index(sorted(trades["date"].unique()))
    out = []
    for top_n in TOP_NS:
        for off in LIMIT_OFFSETS:
            sub = trades[trades["offset"].isna()] if off is None else trades[trades["offset"] == off]
            cand = sub[sub["rank"] <= top_n]
            entry = "stop marché" if off is None else f"stop-limite {off:.2%}"
            for scen in ("mesuré", "1 bp", "3 bp"):
                t = returns(sub, top_n, scen, costs)
                daily = t.groupby("date")["ret"].sum().reindex(days, fill_value=0.0)
                row = common.stats(daily, f"{label} | top {top_n} | {entry} | coûts {scen}")
                row["trades"] = len(t)
                row["exécutés"] = len(t) / max(len(cand), 1)
                out.append(row)
    df = pd.DataFrame(out).set_index("strat")
    cols = ["trades", "exécutés", "CAGR", "sharpe", "maxDD", "jours+"]
    fmt = df[cols].copy()
    for c in ("exécutés", "CAGR", "maxDD", "jours+"):
        fmt[c] = df[c].map(lambda v: f"{v:+.1%}" if c == "CAGR" else f"{v:.1%}")
    fmt["sharpe"] = df["sharpe"].map(lambda v: f"{v:.2f}")
    pd.set_option("display.width", 250)
    print(fmt.to_string())
    return df


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "dev"
    costs = measured_costs()
    print("Coûts mesurés en paper (bp) :", {k: round(v * 1e4, 2) for k, v in costs.items()})
    if name == "holdout":
        print("ATTENTION : HOLDOUT déjà consommé -> pour information seulement, ne valide rien.")
    trades = run(name)
    trades.to_pickle(HERE / f"variantes_trades_{name}.pkl")
    df = report(trades, name.upper(), costs)
    df.to_csv(HERE / f"variantes_resultats_{name}.csv")


if __name__ == "__main__":
    main()
