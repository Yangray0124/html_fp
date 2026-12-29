"""Rebuild the team comparison from local daily caches and check the original D runtime."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from replay_e7_7_competition import DAYS, PUBLIC, ROOT, load_inputs, predict, session_frames
from replay_e7_7_grid import LOCAL as REPLAY
from validate_e7_7_grid import KEY, LOCAL, PHASE1_END, PHASE1_START

RESULTS = ROOT / "results/E7.7"
SETTINGS = {
    "D_selected": ("D", 2, 0.01),
    "C_selected": ("C", 1, 0.01),
    "C_matched": ("C", 2, 0.01),
    "D_original": ("D", 1, 0.1),
    "C_original": ("C", 1, 0.1),
}


def metrics(raw: pd.DataFrame, daily: pd.DataFrame, phase: str) -> pd.DataFrame:
    """Use one vote per session for AR and one vote per stock-day for accuracy."""
    dates = pd.DatetimeIndex(sorted(daily.date.unique()))
    labels = raw[raw.date.isin(dates)].copy()
    if (labels.duplicated(["date", "stock_id"]).any()
            or not labels.groupby("date").size().reindex(dates).eq(50).all()):
        raise ValueError(f"Incomplete {phase} stock dates")
    ret = 100 * (labels["etl:adj_close"] / labels["etl:adj_open"] - 1)
    np.testing.assert_array_equal(labels.y, ret.gt(0).astype(int))
    baseline = pd.DataFrame({"ar_pct": -ret, "correct": ret.le(0)}, index=labels.index)
    baseline = baseline.groupby(labels.date).agg({"ar_pct": "mean", "correct": "sum"})
    np.testing.assert_allclose(baseline.ar_pct, daily.groupby("date").down_pct.first(), atol=1e-9)
    groups = daily.groupby(KEY)
    samples = {name: groups.get_group(key).set_index("date").sort_index()
               for name, key in SETTINGS.items()}
    samples["always_zero"] = baseline
    rows = []
    for name, frame in samples.items():
        if not frame.index.equals(dates):
            raise ValueError(f"{phase}: mismatched sessions for {name}")
        model, lam, rho = SETTINGS.get(name, ("baseline", None, None))
        ar = frame.ar_pct
        rows.append(dict(phase=phase, setting=name, model=model, lambda_=lam, rho=rho,
                         days=len(ar), correct=int(frame.correct.sum()), n=len(ar) * 50,
                         accuracy_pct=100 * frame.correct.sum() / (50 * len(ar)),
                         mean_ar_pct=ar.mean(), daily_sd_pct=ar.std(ddof=1),
                         positive_days=int(ar.gt(0).sum()), vs_zero_mean_pp=(ar-baseline.ar_pct).mean(),
                         competition_total_pct=ar.sum() if phase == "phase2_replay" else np.nan))
    diff = samples["D_selected"].ar_pct - samples["C_matched"].ar_pct
    print(phase, "D minus C at (2, 0.01), mean pp / W / L / T:",
          diff.mean(), (diff > 1e-10).sum(), (diff < -1e-10).sum(), (diff.abs() <= 1e-10).sum())
    return pd.DataFrame(rows).rename(columns={"lambda_": "lambda"})


def benchmark(raw: pd.DataFrame, g: pd.DataFrame, ids: list[str], tx: pd.DataFrame,
              replay: pd.DataFrame) -> None:
    """Time only the single-setting original D prediction on already built features."""
    t = pd.Timestamp("2026-11-25")
    tr, te, base, meta = session_frames(t, raw, g, ids, tx)
    cols = base + PUBLIC
    actual = raw.loc[raw.date == t].set_index("stock_id").loc[ids]
    ret = 100 * (actual["etl:adj_close"] / actual["etl:adj_open"] - 1)
    reference = replay.groupby(KEY).get_group(SETTINGS["D_original"]).set_index("date").loc[t]
    timings = []
    with threadpool_limits(limits=2):
        for i in range(11):
            start = perf_counter()
            estimates = predict(tr, te, cols)[0]
            elapsed = perf_counter() - start
            if i:
                timings.append(1000 * elapsed)
            np.testing.assert_allclose(np.where(estimates > 0, ret, -ret).mean(),
                                       reference.ar_pct, rtol=0, atol=1e-9)
    print("D_original rows / columns / median ms (10 runs):",
          meta["train_rows"], len(cols), round(median(timings), 2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--bundle", type=Path, default=ROOT.parent / "html_fp_local_20261227.zip")
    parser.add_argument("--out", type=Path, default=REPLAY / "team_metrics.csv")
    args = parser.parse_args()
    raw, g, ids, tx, _, _, hashes = load_inputs(args.data, args.bundle)
    if hashes != json.loads((RESULTS / "grid29/inputs.json").read_text(encoding="utf-8")):
        raise ValueError("Input hashes differ from the published replay")
    validation = pd.read_csv(LOCAL / "daily_grid.csv", parse_dates=["date"])
    validation = validation[validation.date.between(PHASE1_START, PHASE1_END)]
    replay = pd.read_csv(REPLAY / "daily.csv", parse_dates=["date"])
    if validation.date.nunique() != 84 or not pd.DatetimeIndex(sorted(replay.date.unique())).equals(DAYS):
        raise ValueError("Expected 84 Phase 1 and 29 Phase 2 dates")
    scores = validation.groupby(KEY).ar_pct.mean()
    for model in ("C", "D"):
        if scores.loc[model].idxmax() != SETTINGS[model + "_selected"][1:]:
            raise ValueError(f"Check the Phase 1 selection for {model}")
    summary = pd.concat([metrics(raw, validation, "phase1_validation"),
                         metrics(raw, replay, "phase2_replay")], ignore_index=True)
    benchmark(raw, g, ids, tx, replay)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.out, index=False, float_format="%.10g")


if __name__ == "__main__":
    main()
