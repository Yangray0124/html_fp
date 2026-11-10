"""E1.3: fixed sine/cosine features vs a linear baseline.

Run from repo root:
  python experiments/e1_3_trigonometric_logistic.py --zip fin_pred_data.zip

Use the SAME 11 lagged inputs as E1.0–E1.2. Train-standardize each x to z,
then compare z, (sin(z), cos(z)), and (z, sin(z), cos(z)). No squares and no
pairwise interactions. Sin/cos frequency fixed to 1 radian per train std dev.
Tune regularization C using 2025 H1 validation CE only. The 2025 H2 and
2026 Jan-May splits have ALREADY been inspected in prior experiments and
must NOT be treated as untouched independent test sets.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from e1_1_logistic_early_stopping import FEATURES, load_features, metrics

VARIANTS = ("linear_only", "sincos_only", "linear_plus_sincos")


class TrigBasis(BaseEstimator, TransformerMixin):
    """Apply a fixed basis to standardized input features."""
    def __init__(self, variant: str = "linear_plus_sincos"):
        self.variant = variant

    def fit(self, X, y=None):
        if self.variant not in VARIANTS:
            raise ValueError(self.variant)
        return self

    def transform(self, X):
        z = np.asarray(X, dtype=float)
        if self.variant == "linear_only":
            return z
        features = [np.sin(z), np.cos(z)]
        if self.variant == "linear_plus_sincos":
            features.insert(0, z)
        return np.hstack(features)

    def get_feature_names_out(self, input_features=None):
        names = np.asarray(input_features if input_features is not None
                           else FEATURES, dtype=str)
        if self.variant == "linear_only":
            return names
        features = [np.array([f"sin({n})" for n in names]),
                    np.array([f"cos({n})" for n in names])]
        if self.variant == "linear_plus_sincos":
            features.insert(0, names)
        return np.concatenate(features)


def make_model(variant: str, C: float) -> Pipeline:
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale_inputs", StandardScaler()),
        ("basis", TrigBasis(variant=variant)),
        ("scale_basis", StandardScaler()),
        ("model", LogisticRegression(C=C, max_iter=1000, solver="lbfgs",
                                     random_state=42)),
    ])


def evaluate(model, frame, name):
    p = model.predict_proba(frame[FEATURES])[:, 1]
    return {
        "split": name,
        "rows": len(frame),
        "actual_up_rate": float(frame.y.mean()),
        "mean_predicted_up_probability": float(p.mean()),
        **metrics(frame.y.to_numpy(dtype=int),
                  frame.realized_return.to_numpy(dtype=float), p),
    }


def make_plots(grid, result, outdir):
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.3))
    for variant in VARIANTS:
        group = grid[grid.variant == variant].sort_values("C")
        axes[0].plot(group.C, group.validation_ce, "o-", label=variant)
        axes[1].plot(group.C, 100 * group.validation_ar, "o-", label=variant)
    axes[0].set(xscale="log", xlabel="C (inverse regularization)",
                ylabel="Validation Cross Entropy", title="Validation CE vs C")
    axes[1].set(xscale="log", xlabel="C (inverse regularization)",
                ylabel="Validation AR (%)", title="Validation AR vs C")
    for ax in axes:
        ax.grid(alpha=.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "validation_by_c.svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    periods = ["validation", "test_2025_h2", "holdout_2026_jan_may"]
    width = .18
    x = np.arange(len(periods))
    for i, variant in enumerate(VARIANTS):
        rows = result[result.variant == variant].set_index("split")
        ax.bar(x + (i - 1.5) * width,
               [100 * rows.loc[p, "ar"] for p in periods],
               width, label=variant)
    ref = result[result.variant == "linear_only"].set_index("split")
    ax.bar(x + 1.5 * width,
           [100 * ref.loc[p, "always_down_ar"] for p in periods],
           width, label="always_down", color="#999999")
    ax.set_xticks(x, periods)
    ax.set(ylabel="AR (%)", title="E1.3 fixed-basis variants vs Always Down")
    ax.grid(axis="y", alpha=.2)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "split_ar.svg")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=Path("fin_pred_data.zip"))
    ap.add_argument("--outdir", type=Path, default=Path("results/E1.3"))
    ap.add_argument("--c-grid", type=float, nargs="+",
                    default=[.001, .01, .1, 1.0])
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    if not all(c > 0 for c in args.c_grid):
        raise ValueError("All C values must be positive.")

    data = load_features(args.zip)
    data[FEATURES] = data[FEATURES].replace([np.inf, -np.inf], np.nan)
    train = data[data.date < "2025-01-01"]
    val = data[(data.date >= "2025-01-01") & (data.date < "2025-07-01")]
    test = data[(data.date >= "2025-07-01") & (data.date < "2026-01-01")]
    hold = data[(data.date >= "2026-01-01") & (data.date < "2026-06-01")]
    if min(map(len, (train, val, test, hold))) == 0:
        raise ValueError("Dataset does not cover expected chronological splits.")

    candidates, split, sensitivity_rows = [], [], []
    config = {
        "experiment_id": "E1.3", "variants": {},
        "C_grid": args.c_grid,
        "frequency": "1 radian per 1 train std dev",
        "input_features": FEATURES,
        "train": "2020-2024", "validation": "2025H1",
        "historical_test": "2025H2",
        "historical_holdout": "2026Jan-May",
        "selection": "min 2025H1 validation cross entropy per variant",
        "warning": "Later splits already inspected; not pristine future tests.",
    }
    for variant in VARIANTS:
        best_c, best_ce = None, float("inf")
        for C in args.c_grid:
            model = make_model(variant, C)
            model.fit(train[FEATURES], train.y)
            t = evaluate(model, train, "train")
            v = evaluate(model, val, "validation")
            candidates.append({
                "variant": variant, "C": C,
                "number_features": len(model.named_steps["model"].coef_[0]),
                "train_ce": t["cross_entropy"],
                "validation_ce": v["cross_entropy"],
                "train_ar": t["ar"], "validation_ar": v["ar"],
                "validation_accuracy": v["accuracy"],
                "validation_predicted_up": v["predicted_up"],
            })
            print(f"{variant}: C={C:g}, val CE={v['cross_entropy']:.6f}, "
                  f"val AR={100*v['ar']:+.4f}%", flush=True)
            if v["cross_entropy"] < best_ce:
                best_c, best_ce = C, v["cross_entropy"]

        chosen = make_model(variant, best_c)
        chosen.fit(train[FEATURES], train.y)
        names = chosen.named_steps["basis"].get_feature_names_out(FEATURES)
        pd.DataFrame({
            "term": names,
            "standardized_weight": chosen.named_steps["model"].coef_.ravel(),
        }).to_csv(args.outdir / f"weights_{variant}.csv", index=False)
        config["variants"][variant] = {
            "selected_C": best_c,
            "selected_validation_ce": best_ce,
            "num_features": len(names),
            "intercept": float(chosen.named_steps["model"].intercept_[0]),
        }
        for frame, label in [
            (train, "train"), (val, "validation"),
            (test, "test_2025_h2"), (hold, "holdout_2026_jan_may")
        ]:
            split.append({
                "variant": variant, "selected_C": best_c,
                **evaluate(chosen, frame, label),
            })

        # Post-hoc sensitivity, NOT a new training/evaluation split:
        # April 11 was identified AFTER inspecting the validation results.
        pred_up = chosen.predict_proba(val[FEATURES])[:, 1] >= .5
        ret = val.realized_return.to_numpy(dtype=float)
        model_ret = np.where(pred_up, ret, -ret)
        event = (val.date == pd.Timestamp("2025-04-11")).to_numpy()
        other = ~event
        gain_all = 2 * np.mean(pred_up * ret)
        event_gain = 2 * np.mean(pred_up[event] * ret[event])
        sensitivity_rows.append({
            "variant": variant,
            "validation_ar_all": 100 * model_ret.mean(),
            "down_ar_all": -100 * ret.mean(),
            "uplift_all_pp": 100 * gain_all,
            "date": "2025-04-11",
            "date_predictions_up": int(pred_up[event].sum()),
            "date_count": int(event.sum()),
            "date_mean_actual_return_pct": 100 * ret[event].mean(),
            "date_mean_uplift_pp": 100 * event_gain,
            "val_without_date_ar_pct": 100 * model_ret[other].mean(),
            "val_without_date_down_ar_pct": -100 * ret[other].mean(),
            "val_without_date_uplift_pp":
                200 * np.mean(pred_up[other] * ret[other]),
            "fraction_of_total_val_uplift_from_date":
                (event.sum() * event_gain / (len(val) * gain_all))
                if gain_all else 0,
        })

    grid = pd.DataFrame(candidates)
    result = pd.DataFrame(split)
    grid.to_csv(args.outdir / "candidate_metrics.csv", index=False)
    result.to_csv(args.outdir / "split_metrics.csv", index=False)
    diagnostic = result.copy()
    diagnostic["uplift_vs_always_down_percentage_points"] = (
        100 * (diagnostic.ar - diagnostic.always_down_ar)
    )
    diagnostic["avg_actual_return_on_predicted_up_pct"] = (
        100 * (diagnostic.ar - diagnostic.always_down_ar)
        / (2 * diagnostic.predicted_up)
    )
    diagnostic[[
        "variant", "split", "rows", "predicted_up",
        "actual_up_rate", "mean_predicted_up_probability",
        "uplift_vs_always_down_percentage_points",
        "avg_actual_return_on_predicted_up_pct",
    ]].to_csv(args.outdir / "predicted_up_diagnostics.csv", index=False)
    pd.DataFrame(sensitivity_rows).to_csv(
        args.outdir / "validation_outlier_sensitivity.csv", index=False)
    (args.outdir / "config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8")
    make_plots(grid, result, args.outdir)
    print(f"Saved results in {args.outdir}")


if __name__ == "__main__":
    main()
