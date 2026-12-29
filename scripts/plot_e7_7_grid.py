"""Plot Phase 1 and the earlier diagnostic sweeps from aggregate CSVs."""
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle


def plot(folder: Path, phase1: bool = False) -> None:
    cmap = LinearSegmentedColormap.from_list(
        "ar", ["#9d402e", "#f4dcc3", "#f4f6f4", "#c6e5dc", "#68b9ac", "#075c56"])
    fig = Figure(figsize=(14, 6 if phase1 else 11), facecolor="#fcfcfa")
    axes = fig.subplots(1 if phase1 else 2, 2, squeeze=False)
    fig.subplots_adjust(left=.065, right=.98, top=.74 if phase1 else .84,
                        bottom=.095 if phase1 else .058, hspace=.43, wspace=.16)
    fig.text(.027, .956, "E7.7   /   Mean daily AR (%)", fontsize=21, weight="bold", color="#162f42")
    fig.text(.027, .89 if phase1 else .921, "λ by row     ρ by column     •     Darker green indicates higher AR within each period. "
             "Amber outlines mark the best setting per model.", color="#374f62", fontsize=11)
    panels = [("validation", "Phase 1 validation    /    Jun 1 – Sep 30, 2026    /    84 days")] if phase1 else [
        ("development", "01    Sep 1 – Nov 12, 2026     /     48 days"),
        ("history", "02    Jan 2023 – Aug 2026     /     872 days"),
    ]
    for row, (name, title) in enumerate(panels):
        frame = pd.read_csv(folder / f"{name}.csv")
        fig.text(.027, .825 if phase1 else .882 - row*.46, title, weight="bold", color="#162f42", fontsize=13)
        for col, (model, label) in enumerate([("C", "C   /   No night session"),
                                                ("D", "D   /   With night session")]):
            ax = axes[row, col]
            grid = frame[frame.model == model].pivot(index="lambda", columns="rho", values="mean_ar_pct")
            arr = grid.to_numpy()
            ax.imshow(arr, aspect="auto", cmap=cmap, vmin=frame.mean_ar_pct.min(),
                      vmax=frame.mean_ar_pct.max(), interpolation="nearest")
            ax.set_title(label, color="#165d62", fontsize=12, pad=6)
            ax.set_xticks(range(len(grid.columns)), [f"{v:g}" for v in grid.columns])
            ax.set_yticks(range(len(grid)), [f"{v:g}" for v in grid.index])
            ax.tick_params(length=0, labelsize=10, pad=5, colors="#2b4356")
            ax.spines[:].set_visible(False)
            for (i, j), v in np.ndenumerate(arr):
                intensity = ax.images[0].norm(v)
                best = v == arr.max()
                label_value = 0 if abs(v) < .00005 else v
                ax.text(j, i, f"{label_value:.4f}", ha="center", va="center", fontsize=9,
                        color="white" if intensity > .82 or intensity < .075 else "#122939",
                        weight="bold" if best else "normal")
                if best:
                    ax.add_patch(Rectangle((j-.48, i-.47), .96, .94, fill=False, lw=2.4, ec="#ffb535"))
    fig.savefig(folder / ("phase1.png" if phase1 else "grid.png"), dpi=130)


if __name__ == "__main__":
    dest = Path(__file__).resolve().parents[1] / "results/E7.7/validation"
    plot(dest)
    plot(dest, phase1=True)
