"""Run all 180 E7.7 settings and extract the three reference models, offline."""
from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from replay_e7_7_competition import DAYS, PUBLIC, ROOT, check_capture, load_inputs, session_frames
from validate_e7_7_grid import KEY, LAMBDAS, RHOS, check_scores, grid_scores
from e7_1_grouped_ridge import YESTERDAY, prepare, time_weights

SETTINGS = list(product(("C", "D"), LAMBDAS, RHOS))
# Best C and D on the 872 earlier sessions, followed by the original D.
REFS = {"C": ("C", 0.01, 10), "D": ("D", 0.1, 10), "D0": ("D", 1, 0.1)}
LOCAL = ROOT / "data/live/E7.7_grid_replay"


def run(data: Path, bundle: Path, out: Path) -> None:
    raw, g, ids, tx, ref, nights, hashes = load_inputs(data, bundle)
    params = pd.DataFrame(SETTINGS, columns=KEY)
    daily, comparisons = [], []
    for t in DAYS:
        train, test, base, meta = session_frames(t, raw, g, ids, tx)
        date = meta["date"]
        if base[:20] != YESTERDAY or meta["train_end"] != ref.loc[date, "previous_session"]:
            raise ValueError(f"Check training cutoff or feature groups on {date}")
        np.testing.assert_allclose(meta["night_pct"], nights.loc[date, "night_open_to_close_pct"],
                                   atol=5.1e-7, rtol=0)
        w = time_weights(train.date, t, 90)
        y = 100 * train.realized_return.to_numpy()
        a, b = prepare(train, test, base + PUBLIC, w)
        scores = grid_scores(a, b, y, w)
        if t in DAYS[[0, 14, 28]]:
            check_scores(pd.concat([train, test], ignore_index=True), base + PUBLIC,
                         len(train), len(train) + len(test), w, y, scores)

        # Reveal the day's outcomes only after prediction. Never write per-stock scores.
        actual = raw.loc[raw.date == t].set_index("stock_id").loc[ids]
        ret = 100 * (actual["etl:adj_close"] / actual["etl:adj_open"] - 1).to_numpy()
        np.testing.assert_array_equal(actual.y, (ret > 0).astype(int))
        np.testing.assert_allclose(-ret.mean(), ref.loc[date, "e00_ar_pct"], atol=1e-9, rtol=0)
        pred = scores > 0
        ar = np.where(pred, ret, -ret).mean(axis=1)
        correct = (pred == (ret > 0)).sum(axis=1)
        daily.append(params.assign(date=date, train_end=meta["train_end"], ar_pct=ar,
                                   correct=correct, up=pred.sum(axis=1), down_pct=-ret.mean()))
        row = {"date": date, "down_ar_pct": -ret.mean()}
        for name, setting in REFS.items():
            idx = SETTINGS.index(setting)
            row[name + "_ar_pct"] = ar[idx]
            row[name + "_correct"] = correct[idx]
        row["D0_matched"] = check_capture(data, date, "D", ids, scores[SETTINGS.index(REFS["D0"])] / 100)
        comparisons.append(row)
        print(date, "OK", flush=True)

    out.mkdir(parents=True, exist_ok=True)
    grid = pd.concat(daily, ignore_index=True)
    grid["cum_pct"] = grid.groupby(KEY).ar_pct.cumsum()
    grid.to_csv(out / "daily.csv", index=False, float_format="%.14g")
    three = pd.DataFrame(comparisons)
    for k in REFS:
        three[k + "_cum_pct"] = three[k + "_ar_pct"].cumsum()
    three.to_csv(out / "three.csv", index=False, float_format="%.14g")
    (out / "inputs.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--bundle", type=Path, default=ROOT.parent / "html_fp_local_20261227.zip")
    parser.add_argument("--out", type=Path, default=LOCAL)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.data, args.bundle, args.out)
