"""Small nested subject-validation pilot for CS2DA hyperparameters.

Validation-subject labels select a configuration. The outer test subject's
labels are used only after the final model has been trained and evaluated.
This is a pilot, not a replacement for nested tuning across all 14 outer folds.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

from run_loso import (
    DEFAULT_FEATURES,
    DEFAULT_RESULTS,
    choose_fusion,
    load_domains,
    metrics,
    train_fold,
)


CANDIDATES = [
    {
        "name": "current_fixed",
        "width": 64,
        "depth": 2,
        "dropout": 0.3,
        "learning_rate": 1e-4,
        "weight_decay": 1e-4,
        "split": 5,
        "domain_weight": 1.0,
        "mmd_weight": 1.0,
        "cmmd_weight": 1.0,
    },
    {
        "name": "lower_alignment",
        "width": 64,
        "depth": 2,
        "dropout": 0.1,
        "learning_rate": 3e-4,
        "weight_decay": 1e-5,
        "split": 5,
        "domain_weight": 0.1,
        "mmd_weight": 0.1,
        "cmmd_weight": 0.1,
    },
    {
        "name": "wider_network",
        "width": 128,
        "depth": 3,
        "dropout": 0.2,
        "learning_rate": 3e-4,
        "weight_decay": 1e-5,
        "split": 5,
        "domain_weight": 0.25,
        "mmd_weight": 0.5,
        "cmmd_weight": 0.5,
    },
    {
        "name": "higher_learning_rate",
        "width": 64,
        "depth": 3,
        "dropout": 0.1,
        "learning_rate": 1e-3,
        "weight_decay": 1e-6,
        "split": 8,
        "domain_weight": 0.25,
        "mmd_weight": 0.25,
        "cmmd_weight": 0.25,
    },
]


def config_for(
    candidate: dict[str, object], epochs: int, batch_size: int
) -> SimpleNamespace:
    values = {
        **candidate,
        "epochs": epochs,
        "batch_size": batch_size,
        "steps_per_epoch": 0,
        "grl_strength": 1.0,
        "mmd_sample_size": 512,
        "verbose": False,
    }
    values.pop("name", None)
    return SimpleNamespace(**values)


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features-dir", type=Path, default=DEFAULT_FEATURES)
    parser.add_argument(
        "--results-dir", type=Path,
        default=DEFAULT_RESULTS / "tuning_pilot_real14",
    )
    parser.add_argument("--outer-test", type=int, default=14)
    parser.add_argument("--validation-subjects", default="12,13")
    parser.add_argument("--pilot-epochs", type=int, default=10)
    parser.add_argument("--final-epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    args = parser.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable")
    device = torch.device(
        "cuda" if args.device == "cuda" or (
            args.device == "auto" and torch.cuda.is_available()
        ) else "cpu"
    )
    torch.set_num_threads(max(1, args.threads))

    sources = load_domains(args.features_dir, "lab", 20)
    targets = load_domains(args.features_dir, "real", 14)
    target_ids = {int(d.subject) for d in targets}
    validation_ids = [
        int(item.strip()) for item in args.validation_subjects.split(",")
        if item.strip()
    ]
    if args.outer_test not in target_ids:
        parser.error(f"Unknown outer test subject: {args.outer_test}")
    if args.outer_test in validation_ids:
        parser.error("The outer test subject cannot also be a validation subject")
    if any(item not in target_ids for item in validation_ids):
        parser.error("A validation subject is outside the available real subjects")
    if not validation_ids or args.pilot_epochs < 1 or args.final_epochs < 1:
        parser.error("Provide validation subjects and positive epoch counts")

    results_dir = args.results_dir.resolve()
    results_dir.mkdir(parents=True, exist_ok=True)
    outer_test = next(d for d in targets if int(d.subject) == args.outer_test)
    validation_rows: list[dict[str, object]] = []
    candidate_rows: list[dict[str, object]] = []

    for candidate in CANDIDATES:
        for validation_subject in validation_ids:
            validation = next(d for d in targets if int(d.subject) == validation_subject)
            inner_train = [
                d for d in targets
                if int(d.subject) not in {args.outer_test, validation_subject}
            ]
            # Keep initialization and batch sampling fixed across candidates.
            seed = args.seed + validation_subject
            config = config_for(candidate, args.pilot_epochs, args.batch_size)
            model, scaler = train_fold(
                sources, inner_train, validation.X, config, seed, device
            )
            rng = np.random.default_rng(seed + 50000)
            predictions, _ = choose_fusion(
                model, sources, inner_train, validation.X, scaler,
                config, rng, device,
            )
            pcc, rmse = metrics(validation.y, predictions["Max"])
            validation_rows.append({
                "candidate": candidate["name"],
                "validation_subject": validation_subject,
                "PCC_Max": pcc,
                "RMSE_Max": rmse,
                "epochs": args.pilot_epochs,
            })
            write_csv(results_dir / "inner_validation.csv", validation_rows)

        rows = [r for r in validation_rows if r["candidate"] == candidate["name"]]
        pcc_values = np.asarray([r["PCC_Max"] for r in rows], dtype=float)
        rmse_values = np.asarray([r["RMSE_Max"] for r in rows], dtype=float)
        candidate_rows.append({
            "candidate": candidate["name"],
            "validation_subjects": len(rows),
            "PCC_Max_mean": float(np.nanmean(pcc_values)),
            "RMSE_Max_mean": float(np.mean(rmse_values)),
        })
        write_csv(results_dir / "candidate_summary.csv", candidate_rows)
        print(
            f"{candidate['name']}: validation PCC={candidate_rows[-1]['PCC_Max_mean']:.4f}, "
            f"RMSE={candidate_rows[-1]['RMSE_Max_mean']:.4f}",
            flush=True,
        )

    best_name = max(
        candidate_rows,
        key=lambda row: (
            row["PCC_Max_mean"],
            -row["RMSE_Max_mean"],
        ),
    )["candidate"]
    best = next(c for c in CANDIDATES if c["name"] == best_name)
    (results_dir / "selected_config.json").write_text(
        json.dumps({
            "selected_by": "mean inner-validation PCC of the Max fusion; RMSE breaks ties",
            "outer_test_subject": args.outer_test,
            "validation_subjects": validation_ids,
            "candidate": best,
            "pilot_epochs": args.pilot_epochs,
            "final_epochs": args.final_epochs,
            "test_labels_used_for_selection": False,
            "note": "Pilot for one outer fold; not a full nested LOSO result.",
        }, indent=2),
        encoding="utf-8",
    )

    outer_train = [d for d in targets if int(d.subject) != args.outer_test]
    final_seed = args.seed + args.outer_test - 1
    final_config = config_for(best, args.final_epochs, args.batch_size)
    model, scaler = train_fold(
        sources, outer_train, outer_test.X, final_config, final_seed, device
    )
    rng = np.random.default_rng(final_seed + 50000)
    predictions, distances = choose_fusion(
        model, sources, outer_train, outer_test.X, scaler,
        final_config, rng, device,
    )
    outer_rows = []
    for method, prediction in predictions.items():
        pcc, rmse = metrics(outer_test.y, prediction)
        outer_rows.append({
            "outer_test_subject": args.outer_test,
            "selected_candidate": best_name,
            "method": method,
            "PCC": pcc,
            "RMSE": rmse,
            "n_windows": len(outer_test.y),
            "test_labels_used_for_training_or_selection": False,
        })
    write_csv(results_dir / "outer_test_subject.csv", outer_rows)
    print(f"Selected: {best_name}; outer test subject: real {args.outer_test}")
    for row in outer_rows:
        print(f"  {row['method']:12s} PCC={row['PCC']:.4f} RMSE={row['RMSE']:.4f}")
    print(f"Results: {results_dir}")


if __name__ == "__main__":
    main()
