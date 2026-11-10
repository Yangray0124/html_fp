"""E0.2 — year-ago same-date direction compared with E0.1 yesterday rule.

Usage from repository root:
    python experiments/e0_2_follow_last_year.py --zip fin_pred_data.zip

For target stock-date t, find last year's SAME calendar month/day. If that
anniversary is not a trading day, use this stock's latest trading date BEFORE
the anniversary (merge_asof backward). This is an intentionally fixed,
non-fitted seasonality heuristic. It uses only labels available well before t.

2026-06-01 through 2026-08-31 was opened for evaluation only AFTER the rule
was specified and explicitly requested by the user. It is no longer an
untouched test set. No further tuning on these results is justified.
"""
from __future__ import annotations

import argparse
import io
import json
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def read_stock_history(zip_path: Path) -> pd.DataFrame:
    blocks = []
    with zipfile.ZipFile(zip_path) as archive:
        stock_ids = json.loads(archive.read("data/info.json"))["Top50@Y"]
        for stock_id in stock_ids:
            df = pd.read_csv(
                io.BytesIO(archive.read(f"data/market/{stock_id}.csv")),
                parse_dates=["date"],
            ).sort_values("date").copy()
            df["yesterday_up"] = df["y"].shift(1)
            df["realized_return"] = (
                df["etl:adj_close"] / df["etl:adj_open"] - 1.0
            )

            # A target of 2026-06-01 looks up 2025-06-01; if no session,
            # choose the latest session ON OR BEFORE 2025-06-01.
            df["anniversary_last_year"] = df.date - pd.DateOffset(years=1)
            history = df[["date", "y"]].rename(columns={
                "date": "matched_last_year_date", "y": "last_year_up"
            }).dropna()
            df = pd.merge_asof(
                df.sort_values("anniversary_last_year"),
                history.sort_values("matched_last_year_date"),
                left_on="anniversary_last_year",
                right_on="matched_last_year_date",
                direction="backward",
            )
            df["stock_id"] = stock_id
            blocks.append(df[[
                "date", "stock_id", "y", "realized_return",
                "yesterday_up", "last_year_up", "matched_last_year_date",
                "anniversary_last_year"
            ]])

    data = pd.concat(blocks, ignore_index=True)
    return data.sort_values(["date", "stock_id"]).reset_index(drop=True)


def measure(data: pd.DataFrame, name: str) -> dict:
    ret = data.realized_return.to_numpy(dtype=float)
    labels = data.y.to_numpy(dtype=int)
    result = {
        "period": name,
        "n": len(data),
        "trading_days": int(data.date.nunique()),
        "actual_up": float(labels.mean()),
        "always_down_ar": float(-ret.mean()),
        "always_up_ar": float(ret.mean()),
        "always_down_accuracy": float(np.mean(labels == 0)),
    }
    for col, short in [
        ("yesterday_up", "yesterday"),
        ("last_year_up", "last_year"),
    ]:
        pred = data[col].to_numpy(dtype=int)
        chosen = pred == 1
        result.update({
            f"{short}_accuracy": float(np.mean(pred == labels)),
            f"{short}_pred_up_rate": float(chosen.mean()),
            f"{short}_signed_ar": float(np.mean((2*pred - 1)*ret)),
            f"{short}_buycash_avg": float(np.mean(pred*ret)),
            f"{short}_buycash_conditional_mean": (
                float(np.mean(ret[chosen])) if chosen.any() else float("nan")
            ),
            f"{short}_buycash_trades": int(chosen.sum()),
        })
    return result


def plot_equity(data: pd.DataFrame, outdir: Path) -> None:
    for period, start, end in [
        ("2021_2025", "2021-01-01", "2026-01-01"),
        ("2026_06_08", "2026-06-01", "2026-09-01"),
    ]:
        block = data[(data.date >= start) & (data.date < end)].copy()
        block["yesterday_direction"] = (
            (2*block.yesterday_up - 1)*block.realized_return
        )
        block["last_year_direction"] = (
            (2*block.last_year_up - 1)*block.realized_return
        )
        block["yesterday_buycash"] = (
            block.yesterday_up*block.realized_return
        )
        block["last_year_buycash"] = (
            block.last_year_up*block.realized_return
        )
        block["always_down"] = -block.realized_return

        # Daily equal-weight stock returns, then compound across dates.
        cols = [
            "yesterday_direction", "last_year_direction",
            "yesterday_buycash", "last_year_buycash", "always_down"
        ]
        daily = block.groupby("date")[cols].mean().sort_index()
        equity = (1+daily).cumprod()
        daily.reset_index().to_csv(
            outdir/f"local_daily_{period}.csv", index=False
        )
        fig, ax = plt.subplots(figsize=(11.5, 5.8))
        for col, label in {
            "yesterday_direction": "Yesterday direction: long/short",
            "last_year_direction": "Year-ago direction: long/short",
            "yesterday_buycash": "Yesterday UP: buy/cash",
            "last_year_buycash": "Year-ago UP: buy/cash",
            "always_down": "Always Down",
        }.items():
            ax.plot(equity.index, equity[col], label=label, lw=1.8)
        ax.axhline(1, color="gray", ls="--", lw=1)
        ax.set(
            title=f"E0.2 — Simulated portfolio equity, {period}",
            xlabel="Date", ylabel="Relative account value (start = 1)"
        )
        ax.legend(fontsize=8)
        ax.grid(alpha=.25)
        fig.tight_layout()
        fig.savefig(outdir/f"equity_{period}.svg")
        fig.savefig(outdir/f"equity_{period}.png", dpi=170)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, default=Path("fin_pred_data.zip"))
    parser.add_argument("--outdir", type=Path, default=Path("results/E0.2"))
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    data = read_stock_history(args.zip)
    data = data.dropna(subset=[
        "y", "realized_return", "yesterday_up", "last_year_up"
    ])
    data = data[
        (data.date >= "2021-01-01") & (data.date <= "2026-08-31")
    ]
    splits = {
        "development_2021_2025": data[
            (data.date >= "2021-01-01") & (data.date < "2026-01-01")
        ],
        "holdout_2026_06_08": data[
            (data.date >= "2026-06-01") & (data.date <= "2026-08-31")
        ],
        "development_2026_01_05": data[
            (data.date >= "2026-01-01") & (data.date < "2026-06-01")
        ],
    }
    for year in range(2021, 2026):
        splits[f"year_{year}"] = data[data.date.dt.year == year]
    result = pd.DataFrame([
        measure(frame, label) for label, frame in splits.items()
    ])
    result.to_csv(args.outdir/"period_metrics.csv", index=False)
    config = {
        "experiment_id": "E0.2",
        "year_ago_rule": (
            "Same stock, one calendar year earlier, same month/day; "
            "if no trading, select latest previous stock trading day"
        ),
        "comparison": "E0.1 yesterday direction and always down/up",
        "selection": "No fitting, no parameters optimized on Test",
        "test": "2026-06-01 through 2026-08-31 (64 dates, 3200 rows)",
        "test_status": "OPENED on user request; NOT pristine anymore",
        "September_2026": "Not present in supplied ZIP",
        "risks": (
            "Transaction costs, feasible shorting, financing, "
            "tax and slippage excluded; adjusted prices are proxies"
        ),
    }
    (args.outdir/"config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    plot_equity(data, args.outdir)
    print(result.to_string(index=False))
    print("Results saved:", args.outdir)


if __name__ == "__main__":
    main()
