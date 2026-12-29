"""Build aggregate competition rankings, comparison charts and two offline HTML reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from plot_e7_7_competition import configure_fonts, plot_grid, plot_three
from replay_e7_7_grid import DAYS, KEY, LOCAL, REFS, ROOT, SETTINGS

TEMPLATES = Path(__file__).parent / "templates"


def render(name: str, payload: dict | list, dest: Path) -> None:
    template = (TEMPLATES / name).read_text(encoding="utf-8")
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (dest / name).write_text(template.replace("__PAYLOAD__", encoded), encoding="utf-8")


def rank(daily: pd.DataFrame, ar: pd.DataFrame, down: pd.Series) -> pd.DataFrame:
    s = daily.groupby(KEY).agg(
        total_pct=("ar_pct", "sum"), avg_pct=("ar_pct", "mean"),
        positive=("ar_pct", lambda x: int((x > 0).sum())), correct=("correct", "sum"),
        sd_pct=("ar_pct", "std"), worst_pct=("ar_pct", "min"),
    )
    s["accuracy_pct"] = s.correct / (len(ar) * 50) * 100
    s["rank"] = s.total_pct.rank(ascending=False, method="min").astype(int)
    s["nov_pct"] = ar.loc[ar.index.str.startswith("2026-11")].sum()
    s["dec_pct"] = ar.loc[ar.index.str.startswith("2026-12")].sum()
    ref = ar[REFS["D0"]]
    s["vs_original_pp"] = s.total_pct - ref.sum()
    s["vs_down_pp"] = s.total_pct - down.sum()
    diff = ar.sub(ref, axis=0)
    s["wins_vs_original"] = diff.gt(1e-12).sum()
    s["losses_vs_original"] = diff.lt(-1e-12).sum()
    s["ties_vs_original"] = len(ar) - s.wins_vs_original - s.losses_vs_original
    # Remove one score at a time, retaining the exact same fitted forecasts.
    omitted = ar.rsub(s.total_pct, axis=1).rank(axis=1, ascending=False, method="min")
    s["top1_if_drop_one"] = omitted.eq(1).sum()
    s["top5_if_drop_one"] = omitted.le(5).sum()
    s["worst_rank_if_drop_one"] = omitted.max().astype(int)
    for file, name in [("validation", "84"), ("history", "872"), ("development", "48")]:
        path = ROOT / f"results/E7.7/validation/{file}.csv"
        prev = pd.read_csv(path).set_index(KEY)
        if not prev.days.eq(int(name)).all() or not prev.index.sort_values().equals(s.index.sort_values()):
            raise ValueError(f"Grid differs from {path}")
        s[f"rank_{name}"] = prev.mean_ar_pct.rank(method="min", ascending=False).astype(int)
        s[f"avg_{name}_pct"] = prev.mean_ar_pct
    s = s.reset_index().sort_values(["rank", *KEY])
    return s[["rank"] + [k for k in s.columns if k != "rank"]]


def report(source: Path, out: Path) -> None:
    daily = pd.read_csv(source / "daily.csv")
    ar = daily.pivot(index="date", columns=KEY, values="ar_pct")
    dates = DAYS.strftime("%Y-%m-%d").tolist()
    if list(ar.index) != dates or list(ar.columns) != SETTINGS or ar.isna().any().any():
        raise ValueError("Expected 29 full sessions for the same 180 settings")
    down = daily.groupby("date").down_pct.first()
    s = rank(daily, ar, down)
    three = pd.read_csv(source / "three.csv")
    if three.date.tolist() != dates:
        raise ValueError("Three-model dates differ from grid")
    for k, setting in REFS.items():
        if abs(three[k + "_ar_pct"].to_numpy() - ar[setting].to_numpy()).max() > 1e-9:
            raise ValueError(f"Grid and reference model {k} disagree")
    out.mkdir(parents=True, exist_ok=True)
    # Preserve the earlier 872-day comparison separately, including the original D.
    three.to_csv(out / "historical_three.csv", index=False, float_format="%.12g")
    correct = daily.pivot(index="date", columns=KEY, values="correct")
    for model, expected in (("C", ("C", 1, 0.01)), ("D", ("D", 2, 0.01))):
        # Select solely by Phase 1 performance. Check that the plotted labels still apply.
        best = s[s.model.eq(model)].sort_values(["rank_84", *KEY]).iloc[0]
        setting = tuple(best[KEY])
        if setting != expected:
            raise ValueError(f"Phase 1 selection changed to {setting}, update chart labels")
        three[model + "_ar_pct"] = ar[setting].to_numpy()
        three[model + "_cum_pct"] = ar[setting].cumsum().to_numpy()
        three[model + "_correct"] = correct[setting].to_numpy()
    s.to_csv(out / "ranking.csv", index=False, encoding="utf-8-sig", float_format="%.10f")
    ar = ar.loc[:, pd.MultiIndex.from_frame(s[KEY])]
    ar.columns = [f"{m}  lambda={l:g}  rho={r:g}" for m, l, r in ar.columns]
    ar.to_csv(out / "by_day.csv", encoding="utf-8-sig", float_format="%.10f")
    ar.cumsum().to_csv(out / "cumulative.csv", encoding="utf-8-sig", float_format="%.10f")
    payload = dict(rows=json.loads(s.to_json(orient="records", double_precision=10)),
                   dates=dates, ar=ar.to_numpy().T.round(10).tolist(), down=down.round(10).tolist())
    render("grid29.html", payload, out)
    render("three.html", json.loads(three.to_json(orient="records", double_precision=12)), out)
    configure_fonts()
    plot_grid(s, out)
    plot_three(three, out)
    print(s[["rank", *KEY, "total_pct", "rank_84", "rank_872", "rank_48"]].head(10).to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=LOCAL)
    parser.add_argument("--out", type=Path, default=LOCAL / "report")
    args = parser.parse_args()
    report(args.source, args.out)
