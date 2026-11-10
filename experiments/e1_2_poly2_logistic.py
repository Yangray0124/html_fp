"""E1.2: degree-2 polynomial features + L2 logistic regression.

Run: python experiments/e1_2_poly2_logistic.py --zip fin_pred_data.zip
2025 H1 validation chooses C by cross entropy. The 2025 H2 and
2026 Jan–May splits are reporting-only; do not use them to choose C.
This is historical backtesting, NOT a live Phase 2 submission script.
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
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from e1_1_logistic_early_stopping import FEATURES, load_features, metrics


def make_model(c: float) -> Pipeline:
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale_input", StandardScaler()),
        ("poly", PolynomialFeatures(degree=2, include_bias=False)),
        ("scale_expanded", StandardScaler()),
        ("logistic", LogisticRegression(C=c, solver="lbfgs",
                                        max_iter=1000, random_state=42)),
    ])


def evaluate(model: Pipeline, frame: pd.DataFrame, name: str) -> dict:
    p = model.predict_proba(frame[FEATURES])[:, 1]
    return {"split": name, "rows": len(frame),
            **metrics(frame.y.to_numpy(dtype=int),
                      frame.realized_return.to_numpy(dtype=float), p)}


def plot_grid(df: pd.DataFrame, output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.4))
    for col, label in [("train_cross_entropy", "Train CE"),
                       ("validation_cross_entropy", "Validation CE")]:
        axes[0].plot(df.C, df[col], marker="o", label=label)
    selected = df.loc[df.validation_cross_entropy.idxmin()]
    axes[0].axvline(selected.C, linestyle="--", label=f"Best C={selected.C:g}")
    axes[0].set(xscale="log", xlabel="C (inverse L2 strength)",
                ylabel="Cross Entropy", title="Degree-2: loss vs C")
    axes[0].legend()
    axes[0].grid(alpha=.25)
    axes[1].plot(df.C, 100 * df.validation_ar, marker="o",
                 label="Validation AR")
    axes[1].axhline(100 * selected.always_down_validation_ar, linestyle=":",
                    label="Always Down AR")
    axes[1].axvline(selected.C, linestyle="--", label=f"Selected C={selected.C:g}")
    axes[1].set(xscale="log", xlabel="C (inverse L2 strength)",
                ylabel="AR (%)", title="Degree-2: Validation AR vs C")
    axes[1].legend()
    axes[1].grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(output.with_suffix(".svg"))
    fig.savefig(output.with_suffix(".png"), dpi=160)
    plt.close(fig)


def plot_ar(df: pd.DataFrame, output: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.3, 4.5))
    xx = np.arange(len(df))
    ax.bar(xx - .18, 100 * df.ar, width=.36, label="E1.2")
    ax.bar(xx + .18, 100 * df.always_down_ar, width=.36,
           label="Always Down")
    ax.set_xticks(xx, df.split.tolist())
    ax.set(ylabel="Average Return Ratio (%)", title="E1.2 vs Always Down")
    ax.legend()
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    fig.savefig(output.with_suffix(".svg"))
    fig.savefig(output.with_suffix(".png"), dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, default=Path("fin_pred_data.zip"))
    parser.add_argument("--outdir", type=Path, default=Path("results/E1.2"))
    parser.add_argument("--c-grid", type=float, nargs="+",
                        default=[.001, .01, .1, 1.0])
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    df = load_features(args.zip)
    df[FEATURES] = df[FEATURES].replace([np.inf, -np.inf], np.nan)
    train = df[df.date < "2025-01-01"]
    val = df[(df.date >= "2025-01-01") & (df.date < "2025-07-01")]
    test = df[(df.date >= "2025-07-01") & (df.date < "2026-01-01")]
    holdout = df[(df.date >= "2026-01-01") & (df.date < "2026-06-01")]
    if any(len(split) == 0 for split in (train, val, test, holdout)):
        raise ValueError("Missing chronological split. Check ZIP.")

    candidates = []
    for c in args.c_grid:
        if c <= 0:
            raise ValueError("All values of C must be positive.")
        model = make_model(c)
        model.fit(train[FEATURES], train.y)
        t = evaluate(model, train, "train")
        v = evaluate(model, val, "validation")
        candidates.append({
            "C": c, "train_cross_entropy": t["cross_entropy"],
            "validation_cross_entropy": v["cross_entropy"],
            "train_accuracy": t["accuracy"],
            "validation_accuracy": v["accuracy"],
            "train_ar": t["ar"], "validation_ar": v["ar"],
            "validation_predicted_up": v["predicted_up"],
            "always_down_validation_ar": v["always_down_ar"],
            "iterations": int(model.named_steps["logistic"].n_iter_[0])
        })
        print(f"C={c:g}: train CE={t['cross_entropy']:.6f}, "
              f"validation CE={v['cross_entropy']:.6f}, "
              f"validation AR={100*v['ar']:+.4f}%")

    grid = pd.DataFrame(candidates).sort_values("C")
    grid.to_csv(args.outdir / "candidate_metrics.csv", index=False)
    best_c = float(grid.loc[grid.validation_cross_entropy.idxmin(), "C"])

    # Freeze C before evaluating either test period.
    selected = make_model(best_c)
    selected.fit(train[FEATURES], train.y)
    split_results = [
        evaluate(selected, frame, name) for frame, name in [
            (train, "train"), (val, "validation"),
            (test, "test_2025_h2"), (holdout, "holdout_2026_jan_may")
        ]
    ]
    all_metrics = pd.DataFrame(split_results)
    all_metrics.to_csv(args.outdir / "split_metrics.csv", index=False)
    names = selected.named_steps["poly"].get_feature_names_out(FEATURES)
    pd.DataFrame({
        "term": names,
        "standardized_weight": selected.named_steps["logistic"].coef_.ravel()
    }).to_csv(args.outdir / "weights.csv", index=False)
    config = {
        "experiment_id": "E1.2", "degree": 2, "selected_C": best_c,
        "intercept": float(selected.named_steps["logistic"].intercept_[0]),
        "c_grid": args.c_grid,
        "selection": "minimum 2025 H1 validation CE (not AR)",
        "train": "2020-2024",
        "validation": "2025 Jan-Jun",
        "test_2025_h2": "2025 Jul-Dec (previously inspected in earlier experiments)",
        "holdout_2026_jan_may": "2026 Jan-May (outside Phase 1)",
        "input_features": FEATURES, "expanded_terms": len(names),
        "pipeline": ["train-only median imputation", "train-only input scaling",
                     "polynomial degree 2 with interactions",
                     "train-only expanded-feature scaling", "L2 Logistic Regression"],
        "note": "Market timestamp alignment still needs live 09:00 verification"
    }
    (args.outdir / "config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    plot_grid(grid, args.outdir / "validation_by_c")
    plot_ar(all_metrics, args.outdir / "split_ar")

    print(f"\nChosen C={best_c:g}; polynomial terms={len(names)}")
    for m in split_results:
        print(f"{m['split']:25s} n={m['rows']:6d}, "
              f"CE={m['cross_entropy']:.6f}, "
              f"Accuracy={100*m['accuracy']:.2f}%, "
              f"AR={100*m['ar']:+.4f}%, "
              f"Up={100*m['predicted_up']:.2f}%, "
              f"Always Down AR={100*m['always_down_ar']:+.4f}%")
    print(f"Saved to {args.outdir}")


if __name__ == "__main__":
    main()
