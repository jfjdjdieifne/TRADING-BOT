#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Section 8.2 (c)(d)(e) from a trade book, no engine rerun:
Leave-One-Coin-Out, Drop-Top-N, 3-month block bootstrap (5000).
Usage: stress_books.py BOOK.csv WINDOW OUTPREFIX"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M


def final_of(tr):
    return float(100 + tr.net_pnl.sum()) if len(tr) else 100.0


def main():
    book, window, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
    tr = pd.read_csv(book)
    tr["coin"] = tr.symbol.str.replace("_5m", "", regex=False)
    rows = []
    for coin in sorted(tr.coin.unique()):
        sub = tr[tr.coin != coin]
        rows.append(dict(test="LOCO", dropped=coin, n_trades=len(sub),
                         final_equity=final_of(sub), n_Rge5=int((sub.R >= 5).sum()),
                         n_Rge10=int((sub.R >= 10).sum())))
    for n in (3, 5, 10):
        sub = tr.drop(tr.nlargest(n, "net_pnl").index)
        rows.append(dict(test="DropTop", dropped=f"top{n}", n_trades=len(sub),
                         final_equity=final_of(sub), n_Rge5=int((sub.R >= 5).sum()),
                         n_Rge10=int((sub.R >= 10).sum())))
    pd.DataFrame(rows).to_csv(f"{prefix}_loco_droptop.csv", index=False)
    mr = M.monthly_returns(tr, window).to_numpy()
    rng = np.random.default_rng(7)
    n = len(mr); finals = []; months_all = []
    blocks = [mr[i:i + 3] for i in range(0, n - 2)]
    for _ in range(5000):
        path = []
        while len(path) < n:
            path.extend(rng.choice(blocks)[0] if False else blocks[rng.integers(len(blocks))])
        path = np.array(path[:n]); months_all.extend(path)
        finals.append(100 * np.prod(1 + path))
    months_all = np.array(months_all); finals = np.array(finals)
    B = dict(median_final=float(np.median(finals)), p5_final=float(np.percentile(finals, 5)),
             mean_final=float(finals.mean()),
             P_month_ge0=float((months_all >= 0).mean()),
             P_month_ge20=float((months_all >= 0.20).mean()),
             P_month_ge50=float((months_all >= 0.50).mean()))
    pd.DataFrame([B]).to_csv(f"{prefix}_bootstrap.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False)); print(B)
    print("STRESS DONE", flush=True)


if __name__ == "__main__":
    main()
