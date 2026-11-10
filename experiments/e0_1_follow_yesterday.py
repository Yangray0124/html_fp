"""E0.1 — Yesterday's direction rule, with a buy/cash comparison.

From the repository root:
  python experiments/e0_1_follow_yesterday.py --zip fin_pred_data.zip

No ML fitting, hyperparameters, or future labels. Uses the course Top50@Y
universe, only trading dates 2020-01-02 through 2025-12-31. The reserved
2026-06 through 2026-08 Phase 1 period is NOT read for this experiment.

Signed rule: yesterday up -> today's long; yesterday down -> today's short.
Buy/cash: yesterday up -> today's long; yesterday down -> stay in cash.
Trading assumed from today's adjusted open to today's adjusted close.
Trade costs, feasibility, real execution prices, and financing are excluded.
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


def load(zip_path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as z:
        ids = json.loads(z.read("data/info.json"))["Top50@Y"]
        blocks = []
        for stock in ids:
            frame = pd.read_csv(io.BytesIO(z.read(f"data/market/{stock}.csv")),
                                parse_dates=["date"]).sort_values("date").copy()
            # Previous AVAILABLE trading row for this particular stock.
            frame["prior_up"] = frame.y.shift(1)
            frame["return"] = frame["etl:adj_close"] / frame["etl:adj_open"] - 1
            frame["stock"] = stock
            blocks.append(frame.loc[frame.date < "2026-01-01",
                                    ["date", "stock", "y", "prior_up", "return"]])
    return (pd.concat(blocks, ignore_index=True)
            .dropna(subset=["y", "prior_up", "return"])
            .sort_values(["date", "stock"]).reset_index(drop=True))


def summarize(d: pd.DataFrame, label: str) -> dict:
    z = d.prior_up.to_numpy(dtype=float)
    r = d["return"].to_numpy(dtype=float)
    labels = d.y.to_numpy(dtype=float)
    return {
        "period": label,
        "stock_dates": len(d),
        "trading_days": d.date.nunique(),
        "actual_up_rate": float(labels.mean()),
        "pred_up_fraction": float(z.mean()),
        "following_accuracy": float(np.mean(z == labels)),
        "contest_ar_follow_direction": float(np.mean((2*z-1)*r)),
        "contest_ar_always_down": float(np.mean(-r)),
        "contest_ar_always_up": float(np.mean(r)),
        "buy_cash_average_return_per_stock_day": float(np.mean(z*r)),
        "buy_cash_mean_return_when_traded": float(np.mean(r[z == 1])),
        "buy_cash_trade_fraction": float(np.mean(z)),
    }


def plots(d: pd.DataFrame, outdir: Path) -> dict:
    work = d.assign(
        follow_direction=(2*d.prior_up-1)*d["return"],
        buy_cash=d.prior_up*d["return"],
        always_down=-d["return"],
        always_up=d["return"],
    )
    day = work.groupby("date")[[
        "follow_direction", "buy_cash", "always_down", "always_up"
    ]].mean().sort_index()
    names = {
        "follow_direction": "Yesterday direction: long/short",
        "buy_cash": "Yesterday up: buy, else cash",
        "always_down": "Always Down: short all",
        "always_up": "Always Up: long all",
    }
    eq = (1+day).cumprod()
    fig, ax = plt.subplots(figsize=(12.5, 6.4))
    for column, name in names.items():
        ax.plot(eq.index, eq[column], label=name, linewidth=1.65)
    ax.axhline(1, color="gray", lw=.8, ls="--")
    ax.set(title="E0.1 — Equal-weight simulated account value, 2020–2025",
           xlabel="Trading date", ylabel="Illustrative account value (initial = 1)")
    ax.legend(fontsize=9)
    ax.grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(outdir / "equity_curve_2020_2025.svg")
    fig.savefig(outdir / "equity_curve_2020_2025.png", dpi=160)
    plt.close(fig)

    # Compact monthly display for the GitHub README, sampled from exactly
    # the SAME daily-compounded equity curves (not compounded monthly means).
    monthly = eq.resample("ME").last()
    fig, ax = plt.subplots(figsize=(11.2, 5.1))
    for column, name in names.items():
        ax.plot(monthly.index, monthly[column], label=name, linewidth=1.8)
    ax.axhline(1, color="gray", lw=.8, ls="--")
    ax.set(title="E0.1 — Monthly snapshots of daily-compounded equity, 2020–2025",
           xlabel="Trading date", ylabel="Simulated account value (initial = 1)")
    ax.legend(fontsize=8)
    ax.grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(outdir / "equity_curve_monthly_2020_2025.svg")
    plt.close(fig)

    yr = day.assign(year=day.index.year).groupby("year").mean()
    x = np.arange(len(yr))
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    width = .2
    for j, (column, name) in enumerate(names.items()):
        ax.bar(x+(j-1.5)*width, yr[column]*100,
               width=width, label=name)
    ax.set(xticks=x, xticklabels=yr.index, ylabel="Average stock-day return (%)",
           title="E0.1 — Annual mean return by rule")
    ax.axhline(0, color="gray", lw=.8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=.2)
    fig.tight_layout()
    fig.savefig(outdir / "yearly_ar_2020_2025.svg")
    fig.savefig(outdir / "yearly_ar_2020_2025.png", dpi=160)
    plt.close(fig)
    return {k: float(eq[k].iloc[-1]) for k in names}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--zip", type=Path, default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir", type=Path, default=Path("results/E0.1"))
    args = p.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    d = load(args.zip)
    rows = [summarize(d, "2020-2025 full")]
    rows.extend(summarize(sub, str(year)) for year, sub
                in d.groupby(d.date.dt.year))
    pd.DataFrame(rows).to_csv(args.outdir/"period_metrics.csv", index=False)
    eq = plots(d, args.outdir)
    config = {
        "experiment_id": "E0.1",
        "date_range": "2020-01-02 through 2025-12-31",
        "universe": "Top50@Y",
        "rule": "previous stock trading day's y predicts today's y",
        "comparison": "buy only if previous day up; otherwise cash",
        "no_model_training": True,
        "compound_equity": "geometric product of 1+daily average returns; not contest AR",
        "terminal_simulated_equity": eq,
        "held_out": "2026-06-01 through 2026-08-31; no labels used",
        "cautions": ["not adjusted for costs, tax, slippage or short-sale feasibility",
                     "adjusted historical open/close are not guaranteed executable prices",
                     "all stock-date observations are correlated within day"],
    }
    (args.outdir/"config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    for row in rows:
        print(f"{row['period']:14s}  samples={row['stock_dates']:5d}  "
              f"accuracy={row['following_accuracy']:.2%}  "
              f"signed AR={row['contest_ar_follow_direction']:.4%}  "
              f"buy/cash AR={row['buy_cash_average_return_per_stock_day']:.4%}")
    print("Simulated terminal account values:", eq)


if __name__ == "__main__":
    main()
