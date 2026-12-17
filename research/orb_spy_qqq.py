r"""Test de l'ORB 15 min sur SPY + QQQ (voir PROTOCOLE_ORB_SPY_QQQ.md).

    venv\Scripts\python research\orb_spy_qqq.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import common  # noqa: I001  (ajoute la racine du projet au chemin : à importer en premier)
import backtest
import config
from orb_variants import overrides

HERE = Path(__file__).resolve().parent
TEST = ("2025-01-01", "2026-12-31")
COSTS = (1, 2, 3, 5)


def main():
    rows = []
    for label, period in (("DEV", common.DEV), ("TEST 2025-26", TEST)):
        market = common.load(["SPY", "QQQ"], period)
        for bps in COSTS:
            with overrides(SLIPPAGE_BPS=bps):
                res = backtest.run_backtest(market)
            eq = res.daily_equity
            r = eq.pct_change().fillna(eq.iloc[0] / config.INITIAL_CAPITAL - 1)
            row = common.stats(r, f"{label} | {bps} bp")
            row["trades"] = len(res.trades)
            rows.append(row)
            print(f"fini : {label} {bps} bp", flush=True)
    common.show(rows)
    pd.DataFrame(rows).to_csv(HERE / "orb_spy_qqq_resultats.csv", index=False)


if __name__ == "__main__":
    main()
