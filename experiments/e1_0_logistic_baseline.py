"""NTU ML 2026 final project: simple leakage-aware Logistic Regression baseline.

Usage:
  pip install pandas numpy scikit-learn
  python logistic_regression_baseline.py --zip fin_pred_data.zip

For educational backtesting. Does NOT produce Phase 2 submissions, because the ZIP
ends at 2026-08-31 and does not contain up-to-date live features.
"""
import argparse
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def load_features(zip_path: str) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as z:
        selected_ids = json.loads(z.read("data/info.json"))["Top50@Y"]
        market = pd.read_csv(io.BytesIO(z.read("data/global/global_data.csv")), parse_dates=["date"])
        market = market.sort_values("date")
        market["nasdaq_return"] = market["^IXIC"].pct_change(fill_method=None)
        market["sp500_return"] = market["^GSPC"].pct_change(fill_method=None)

        all_stocks = []
        for stock_id in selected_ids:
            d = pd.read_csv(io.BytesIO(z.read(f"data/market/{stock_id}.csv")), parse_dates=["date"])
            d = d.sort_values("date").copy()
            close = d["etl:adj_close"]
            open_ = d["etl:adj_open"]
            volume = d["price:成交股數"]

            # To predict y on date t, only use information available BEFORE date t.
            # Every stock feature below is delayed by at least one trading day.
            d["prev_intraday_return"] = (close / open_ - 1).shift(1)
            d["prev_close_return"] = close.pct_change(fill_method=None).shift(1)
            d["prev_volume_ratio"] = (volume / volume.rolling(20, min_periods=5).mean()).shift(1)
            d["prev_rsi"] = d["RSI"].shift(1)
            d["prev_atr_ratio"] = (d["ATR"] / close).shift(1)
            d["prev_sma_gap"] = (close / d["SMA"] - 1).shift(1)
            d["prev_macd_ratio"] = (d["MACD"] / close).shift(1)
            d["prev_foreign_volume_ratio"] = (
                d["institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)"] / volume
            ).shift(1)

            # This is a deliberately conservative date-alignment baseline.
            # For live deployment, use real publication timestamps (Taipei time)
            # for every US/global feature and ensure it exists by the 09:00 deadline.
            d = d.merge(market[["date", "nasdaq_return", "sp500_return", "^VIX"]], how="left", on="date")
            d["prev_nasdaq_return"] = d["nasdaq_return"].shift(1)
            d["prev_sp500_return"] = d["sp500_return"].shift(1)
            d["prev_vix"] = d["^VIX"].shift(1)

            # Returns below are the targets/outcomes; never pass them as features!
            d["realized_return"] = close / open_ - 1
            d["stock_id"] = stock_id
            all_stocks.append(d[["date", "stock_id", "y", "realized_return"] +
                                [c for c in d.columns if c.startswith("prev_")]])
    return pd.concat(all_stocks, ignore_index=True)


def evaluate(name: str, data: pd.DataFrame, model, features: list[str]):
    predictions = model.predict(data[features])
    returns = data["realized_return"].to_numpy()
    ar = np.mean((2 * predictions - 1) * returns)
    always_down = -np.mean(returns)
    print(f"{name:10s} | rows={len(data):6d} | accuracy={accuracy_score(data['y'], predictions)*100:5.2f}%"
          f" | AR={ar*100:+.4f}% | always-down AR={always_down*100:+.4f}%"
          f" | predicted-up={predictions.mean()*100:5.2f}%")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--zip", default="fin_pred_data.zip", help="Path to the provided ZIP file")
    p.add_argument("--outdir", default="results/E1.0", type=Path)
    args = p.parse_args()
    df = load_features(args.zip)
    features = [c for c in df.columns if c.startswith("prev_")]
    df[features] = df[features].replace([np.inf, -np.inf], np.nan)

    # Keep the future completely out of training and hyperparameter decisions.
    train = df[df.date < "2025-01-01"]
    validation = df[(df.date >= "2025-01-01") & (df.date < "2025-07-01")]
    test = df[(df.date >= "2025-07-01") & (df.date < "2026-01-01")]

    model = make_pipeline(
        SimpleImputer(strategy="median"),  # fit on training rows only
        StandardScaler(),                    # fit on training rows only
        LogisticRegression(max_iter=1000),
    )
    model.fit(train[features], train["y"])
    print("Predict y_t from PREVIOUS available market data; 50 selected stocks, one shared model")
    records = []
    for name, chunk in [("train", train), ("validation", validation), ("test", test)]:
        evaluate(name, chunk, model, features)
        yp = model.predict(chunk[features])
        ret = chunk["realized_return"].to_numpy()
        records.append(dict(split=name, rows=len(chunk),
                            accuracy=float(accuracy_score(chunk["y"], yp)),
                            ar=float(np.mean((2 * yp - 1) * ret)),
                            predicted_up=float(yp.mean()),
                            always_down_ar=float(-np.mean(ret))))
    args.outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(args.outdir / "split_metrics.csv", index=False)
    pd.DataFrame({"feature": features,
                  "standardized_weight": model[-1].coef_.ravel()}).to_csv(
        args.outdir / "weights.csv", index=False)
    (args.outdir / "config.json").write_text(json.dumps({
        "experiment_id": "E1.0",
        "model": "sklearn LogisticRegression(lbfgs)",
        "max_iter": 1000,
        "selection": "no validation tuning",
        "features": features,
        "train_end": "2024-12-31",
        "validation": "2025-01 through 2025-06",
        "test": "2025-07 through 2025-12"
    }, indent=2), encoding="utf-8")
    print("\nWARNING: this is a research backtest, not an order-execution or profit guarantee.")


if __name__ == "__main__":
    main()