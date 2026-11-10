"""Plot validation and test AR from stored aggregate experiment metrics."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

root = Path(__file__).resolve().parents[1] / "results"
e10 = pd.read_csv(root / "E1.0" / "split_metrics.csv").set_index("split")
e11 = pd.read_csv(root / "E1.1" / "split_metrics.csv").set_index("split")
labels = ["E0.0 Always Down", "E1.0 Logistic", "E1.1 Mini-batch"]
val = [e10.loc["validation", "always_down_ar"], e10.loc["validation", "ar"], e11.loc["validation", "ar"]]
test = [e10.loc["test", "always_down_ar"], e10.loc["test", "ar"], e11.loc["test", "ar"]]
fig, ax = plt.subplots(figsize=(9, 4.6))
x = list(range(len(labels)))
ax.bar([i - .18 for i in x], [100 * v for v in val], width=.36, label="Validation AR")
ax.bar([i + .18 for i in x], [100 * v for v in test], width=.36, label="Test AR")
ax.set_xticks(x, labels)
ax.set(ylabel="Average return ratio (%)", title="Historical AR comparison")
ax.legend()
ax.grid(axis="y", alpha=.2)
fig.tight_layout()
fig.savefig(root / "comparison_ar.svg")
print("Updated", root / "comparison_ar.svg")
