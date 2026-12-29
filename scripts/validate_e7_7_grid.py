"""E7.7 expanding-window validation. The last input date is 2026-11-12."""
from __future__ import annotations

import argparse
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

from predict_nov18_D_us2_aligned import ROOT, align
from e6_0_daily_online import read_inputs, sha, time_weights
from e7_1_grouped_ridge import YESTERDAY, features, prepare
from e7_2_public_futures import PUBLIC, add_public, public_features

END = pd.Timestamp("2026-11-12")
DEV = pd.Timestamp("2026-09-01")
PHASE1_START = pd.Timestamp("2026-06-01")
PHASE1_END = pd.Timestamp("2026-09-30")
LAMBDAS = (0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10, 50, 100)
RHOS = (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 10)
GRID = list(product(LAMBDAS, RHOS))
KEY = ["model", "lambda", "rho"]
LOCAL = ROOT / "data/live/E7.7_validation"


def load_panel(folder: Path) -> tuple[pd.DataFrame, list[str]]:
    raw, g, ids = read_inputs(folder / "fin_pred_data.zip", folder / "1112.zip", END)
    tx = pd.read_csv(folder / "live/E7.2/taifex/TX_all.csv", dtype=str)
    tx = tx.loc[pd.to_datetime(tx["交易日期"]) <= END]
    panel, base, _ = features(raw, g)
    panel, _ = add_public(panel, public_features(tx))
    panel, _ = align(panel, g)
    if len(base) != 63 or base[:20] != YESTERDAY or len(PUBLIC) != 7:
        raise ValueError("Unexpected E7.7 feature groups")
    if set(panel.stock_id) != set(ids) or panel.duplicated(["date", "stock_id"]).any():
        raise ValueError("Unexpected stocks or duplicate rows")
    if not panel.last_stock_source_date.lt(panel.date).all() or panel.date.max() != END:
        raise ValueError("Check stock lag and validation horizon")
    return panel.sort_values(["date", "stock_id"]).reset_index(drop=True), base + PUBLIC


def standardize(x: np.ndarray, test: np.ndarray, w: np.ndarray,
                sparse: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Equivalent to E7.1 prepare, computing medians only for columns needing them."""
    a = x.copy(order="F")
    b = test.copy()
    for j in sparse:
        missing = np.isnan(a[:, j])
        if missing.any() or np.isnan(b[:, j]).any():
            median = np.median(a[~missing, j]) if not missing.all() else 0.0
            a[missing, j] = median
            b[np.isnan(b[:, j]), j] = median
    p = w / w.sum()
    mean = p @ a
    a -= mean
    b -= mean
    sd = np.sqrt(np.einsum("ij,i,ij->j", a, p, a))
    sd[sd <= 1e-10] = 1
    for z in (a, b):
        z /= sd
        np.clip(z, -10, 10, out=z)
    center = p @ a
    a -= center
    b -= center
    return a, b


def grid_scores(a: np.ndarray, b: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    # Preprocessing is per column. C and D share the first 63 columns exactly.
    p = w / w.sum()
    mu = p @ y
    gram = a.T @ (p[:, None] * a)
    rhs = a.T @ (p * (y - mu))
    scores = []
    for size in (63, 70):
        for lam, rho in GRID:
            lhs = gram[:size, :size].copy()
            penalty = np.full(size, lam, dtype=float)
            penalty[:len(YESTERDAY)] *= rho
            lhs.flat[::size + 1] += penalty
            beta = solve(lhs, rhs[:size], assume_a="pos", check_finite=False)
            scores.append(mu + b[:, :size] @ beta)
    if not np.isfinite(scores).all():
        raise ValueError("Nonfinite prediction")
    return np.asarray(scores)


def check_scores(panel: pd.DataFrame, cols: list[str], start: int, stop: int,
                 w: np.ndarray, y: np.ndarray, scores: np.ndarray) -> None:
    """Check against the original preprocessing and a separate sklearn solver."""
    for offset, size in enumerate((63, 70)):
        a, b = prepare(panel.iloc[:start], panel.iloc[start:stop], cols[:size], w)
        for lam, rho in ((0.001, 0.01), (1, 0.1), (1, 2), (100, 10)):
            scale = np.ones(size)
            scale[:20] = np.sqrt(rho)
            model = Ridge(alpha=lam * w.sum()).fit(a / scale, y, sample_weight=w)
            expected = model.predict(b / scale)
            np.testing.assert_allclose(scores[offset * len(GRID) + GRID.index((lam, rho))],
                                       expected, rtol=1e-8, atol=1e-9)


def evaluate(folder: Path) -> pd.DataFrame:
    panel, cols = load_panel(folder)
    x = np.asfortranarray(panel[cols].to_numpy(float))
    sparse = np.flatnonzero(np.isnan(x).any(axis=0))
    counts = panel.loc[panel.date >= "2023-01-01"].groupby("date").size()
    dates = counts.index[counts == 50]
    if len(dates[dates >= DEV]) != 48 or dates[-1] != END:
        raise ValueError("Incomplete development dates")
    print(f"Scoring {len(dates)} complete dates, skipping {len(counts)-len(dates)} partial dates",
          flush=True)
    params = pd.DataFrame(product(("C", "D"), LAMBDAS, RHOS), columns=KEY)
    blocks = []
    checks = {dates[0], dates[len(dates)//2], dates[-1], DEV, PHASE1_START, PHASE1_END}
    for i, date in enumerate(dates):
        start = int(panel.date.searchsorted(date))
        stop = start + 50
        today = panel.iloc[start:stop]
        if today.tx_night_missing.any() or not today.date.eq(date).all():
            raise ValueError(f"Missing inputs at {date}")
        w = time_weights(panel.date.iloc[:start], date, 90)
        y = 100 * panel.realized_return.iloc[:start].to_numpy()
        a, b = standardize(x[:start], x[start:stop], w, sparse)
        scores = grid_scores(a, b, y, w)
        if date in checks:
            check_scores(panel, cols, start, stop, w, y, scores)
        pred = scores > 0
        actual = 100 * today.realized_return.to_numpy()
        blocks.append(params.assign(date=date, ar_pct=np.where(pred, actual, -actual).mean(axis=1),
                                    correct=(pred == (actual > 0)).sum(axis=1),
                                    down_pct=-actual.mean()))
        if (i+1) % 100 == 0 or date in checks:
            print(i+1, date.date(), flush=True)
    return pd.concat(blocks, ignore_index=True)


def summarize(frame: pd.DataFrame) -> pd.DataFrame:
    stats = frame.groupby(KEY).agg(
        days=("date", "size"), mean_ar_pct=("ar_pct", "mean"), total_ar_pct=("ar_pct", "sum"),
        daily_sd_pct=("ar_pct", "std"), positive_days=("ar_pct", lambda x: int((x > 0).sum())),
        accuracy_pct=("correct", "mean"),
    ).reset_index()
    stats["accuracy_pct"] *= 100 / 50
    return stats.sort_values(["mean_ar_pct", *KEY], ascending=[False, True, True, True])


def report(daily: pd.DataFrame, out: Path) -> None:
    # The earlier data are for stability and forward selection, never a blind test.
    counts = daily.groupby("date").size()
    if not counts.eq(180).all() or daily.duplicated(["date", *KEY]).any():
        raise ValueError("Grid coverage differs across days")
    # The earlier diagnostics overlap Phase 1. Only the 84 Phase 1 sessions select parameters.
    phase1 = daily[daily.date.between(PHASE1_START, PHASE1_END)]
    dates = phase1.date.drop_duplicates().sort_values()
    if len(dates) != 84 or dates.min() != PHASE1_START or dates.max() != PHASE1_END:
        raise ValueError("Expected 84 complete Phase 1 sessions from June 1 to September 30")
    validation = summarize(phase1)
    recent = daily.date >= DEV
    history = summarize(daily[~recent])
    dev = summarize(daily[recent])
    fmt = "%.10g"
    validation.to_csv(out / "validation.csv", index=False, float_format=fmt)
    dev.to_csv(out / "development.csv", index=False, float_format=fmt)
    history.to_csv(out / "history.csv", index=False, float_format=fmt)
    periods = daily.date.dt.year.astype(str) + np.where(daily.date.dt.month <= 6, "H1", "H2")
    periods = periods.mask(daily.date.dt.year.eq(2026), "2026_Jan_Aug").mask(recent, "2026_Sep_Nov12")
    panels = []
    forward = []
    for period, frame in daily.groupby(periods, sort=True):
        first = frame.date.min()
        scores = summarize(frame)
        panels.append(scores.assign(period=period))
        prior = daily[daily.date < first]
        if prior.empty:
            continue
        # Primary criterion: unrounded mean daily AR. Exact ties use model, lambda, rho.
        candidates = summarize(prior)
        down = frame.groupby("date").down_pct.first().mean()
        for name in ("C", "D"):
            pick = candidates[candidates.model == name].iloc[0]
            selected = scores[(scores.model == name) & scores["lambda"].eq(pick["lambda"])
                              & scores.rho.eq(pick.rho)].iloc[0]
            forward.append(dict(period=period, prior_end=prior.date.max().date(),
                                prior_days=pick.days, prior_ar_pct=pick.mean_ar_pct,
                                selected_overall=(pick.name == candidates.index[0]),
                                always_down_pct=down,
                                **selected.to_dict()))
    pd.concat(panels).to_csv(out / "periods.csv", index=False, float_format=fmt)
    pd.DataFrame(forward).to_csv(out / "forward.csv", index=False, float_format=fmt)
    comparison = []
    for name, frame in (("phase1", phase1), ("development", daily[recent]), ("history", daily[~recent])):
        paired = frame.pivot(index=["lambda", "rho", "date"], columns="model", values="ar_pct")
        delta = paired.D - paired.C
        metrics = pd.DataFrame({"D_minus_C_pp": delta, "D_wins": delta.gt(0),
                                "C_wins": delta.lt(0), "ties": delta.eq(0)})
        comparison.append(metrics.groupby(level=[0, 1]).agg(
            {"D_minus_C_pp": "mean", "D_wins": "sum", "C_wins": "sum", "ties": "sum"}
        ).reset_index().assign(period=name))
    pd.concat(comparison).to_csv(out / "night.csv", index=False, float_format=fmt)
    print(validation.head(6).to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--out", type=Path, default=LOCAL, help="Folder for aggregate tables")
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        daily = evaluate(args.data)
    args.out.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    daily.to_csv(LOCAL / "daily_grid.csv", index=False, float_format="%.14g")
    inputs = ("fin_pred_data.zip", "1112.zip", "live/E7.2/taifex/TX_all.csv")
    (args.out / "inputs.sha256").write_text(
        "".join(f"{sha(args.data / path)}  {path}\n" for path in inputs), encoding="utf-8")
    report(daily, args.out)


if __name__ == "__main__":
    main()
