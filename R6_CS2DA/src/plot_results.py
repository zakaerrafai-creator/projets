"""Plot CS2DA LOSO results against the paper's reported reference rows."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUMMARY = PROJECT_ROOT / "results" / "cs2da_loso_summary.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "results" / "cs2da_comparison.png"

PAPER = {
    "SVR source-only": {"PCC_mean": 0.5236, "PCC_std": 0.1551,
                        "RMSE_mean": 0.2106, "RMSE_std": 0.0793},
    "CS2DA Max (article)": {"PCC_mean": 0.6636, "PCC_std": 0.1321,
                            "RMSE_mean": 0.1365, "RMSE_std": 0.0689},
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.summary.exists():
        raise FileNotFoundError(
            f"No summary at {args.summary}; run src/run_loso.py first."
        )

    with args.summary.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    own = {
        row["method"]: {
            "PCC_mean": float(row["PCC_mean"]),
            "PCC_std": float(row["PCC_std"]),
            "RMSE_mean": float(row["RMSE_mean"]),
            "RMSE_std": float(row["RMSE_std"]),
        }
        for row in rows
    }

    selected = ["Source Only", "Target Only", "All", "Max", "Proportion", "SoftMax"]
    data = {**PAPER}
    for method in selected:
        if method in own:
            data[f"Our {method}"] = own[method]
    labels = list(data)
    pcc = [data[k]["PCC_mean"] for k in labels]
    pcc_std = [data[k]["PCC_std"] for k in labels]
    rmse = [data[k]["RMSE_mean"] for k in labels]
    rmse_std = [data[k]["RMSE_std"] for k in labels]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    colors = [
        "#73808c" if k in PAPER else "#3275a8" if "Max" in k else "#6c9e76"
        for k in labels
    ]
    x = np.arange(len(labels))
    axes[0].bar(x, pcc, yerr=pcc_std, capsize=3, color=colors)
    axes[0].set_ylabel("PCC (higher is better)")
    axes[0].set_title("Pearson correlation")
    axes[0].set_ylim(-0.1, 1.0)
    axes[1].bar(x, rmse, yerr=rmse_std, capsize=3, color=colors)
    axes[1].set_ylabel("RMSE (lower is better)")
    axes[1].set_title("Prediction error")
    for ax in axes:
        ax.set_xticks(x, labels, rotation=35, ha="right")
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("CS2DA LOSO results — comparison is indicative")
    fig.tight_layout()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160, bbox_inches="tight")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
