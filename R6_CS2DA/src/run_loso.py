"""Train and evaluate the CS2DA model with real-subject LOSO evaluation."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import time
from pathlib import Path
from typing import NamedTuple

import numpy as np
import torch
from scipy.stats import pearsonr
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.nn import functional as F

from cs2da import CS2DA, conditional_mmd, multi_kernel_mmd, reverse_gradient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FEATURES = PROJECT_ROOT / "results" / "features"
DEFAULT_RESULTS = PROJECT_ROOT / "results"


class Domain(NamedTuple):
    subject: str
    X: np.ndarray
    y: np.ndarray | None


def load_domains(folder: Path, scenario: str, expected_count: int) -> list[Domain]:
    domains = []
    for subject_id in range(1, expected_count + 1):
        path = folder / f"features_{scenario}_{subject_id}.npz"
        if not path.exists():
            raise FileNotFoundError(
                f"Missing features: {path}. Run prepare_features.py first."
            )
        with np.load(path) as data:
            X = np.asarray(data["X"], dtype=np.float32)
            y = np.asarray(data["y"], dtype=np.float32).reshape(-1)
        if X.ndim != 2 or X.shape[1] != 90:
            raise ValueError(f"{path} must contain an (n, 90) feature matrix")
        if len(X) != len(y) or len(y) < 2:
            raise ValueError(f"Unmatched or insufficient X/y in {path}")
        if not np.isfinite(X).all() or not np.isfinite(y).all():
            raise ValueError(f"Non-finite values in {path}")
        if y.min() < 0 or y.max() > 1:
            raise ValueError(f"PERCLOS labels outside [0, 1] in {path}")
        domains.append(Domain(str(subject_id), X, y))
    return domains


def balanced_batch(
    domains: list[Domain],
    batch_size: int,
    rng: np.random.Generator,
    device: torch.device,
    labeled: bool = True,
) -> tuple[torch.Tensor, torch.Tensor | None, torch.Tensor]:
    domain_ids = np.arange(batch_size, dtype=np.int64) % len(domains)
    rng.shuffle(domain_ids)
    xs = np.empty((batch_size, domains[0].X.shape[1]), dtype=np.float32)
    ys = np.empty((batch_size,), dtype=np.float32) if labeled else None
    for row, domain_id in enumerate(domain_ids):
        domain = domains[int(domain_id)]
        sample_id = int(rng.integers(0, len(domain.X)))
        xs[row] = domain.X[sample_id]
        if labeled:
            if domain.y is None or ys is None:
                raise ValueError("A labeled batch was requested for an unlabeled domain")
            ys[row] = domain.y[sample_id]
    return (
        torch.from_numpy(xs).to(device),
        None if ys is None else torch.from_numpy(ys).to(device),
        torch.from_numpy(domain_ids).to(device),
    )


def train_fold(
    source_domains: list[Domain],
    target_train_domains: list[Domain],
    target_test_X: np.ndarray,
    args: argparse.Namespace,
    seed: int,
    device: torch.device,
) -> tuple[CS2DA, StandardScaler]:
    # Fit feature scaling on labeled training domains only. The held-out
    # subject's labels and its feature distribution do not fit this scaler.
    scaler = StandardScaler()
    scaler.fit(np.concatenate([d.X for d in source_domains + target_train_domains]))
    source_domains = [
        Domain(d.subject, scaler.transform(d.X).astype(np.float32), d.y)
        for d in source_domains
    ]
    target_train_domains = [
        Domain(d.subject, scaler.transform(d.X).astype(np.float32), d.y)
        for d in target_train_domains
    ]
    test_domain = Domain(
        "held_out",
        scaler.transform(target_test_X).astype(np.float32),
        None,
    )
    target_domains_for_discriminator = target_train_domains + [test_domain]

    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = CS2DA(
        input_size=source_domains[0].X.shape[1],
        source_domains=len(source_domains),
        target_domains_with_test=len(target_domains_for_discriminator),
        width=args.width,
        depth=args.depth,
        dropout=args.dropout,
    ).to(device)
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    regression_loss = nn.MSELoss()

    if args.steps_per_epoch > 0:
        steps = args.steps_per_epoch
    else:
        steps = max(
            1,
            math.ceil(
                max(
                    sum(len(d.X) for d in source_domains),
                    sum(len(d.X) for d in target_train_domains),
                )
                / args.batch_size
            ),
        )

    model.train()
    for epoch in range(args.epochs):
        running_loss = 0.0
        for _ in range(steps):
            xs, ys, source_ids = balanced_batch(
                source_domains, args.batch_size, rng, device, labeled=True
            )
            xt, yt, target_ids = balanced_batch(
                target_train_domains, args.batch_size, rng, device, labeled=True
            )
            xu, _, test_ids = balanced_batch(
                [test_domain], args.batch_size, rng, device, labeled=False
            )
            if ys is None or yt is None:
                raise RuntimeError("Training labels unexpectedly missing")

            optimizer.zero_grad(set_to_none=True)
            z_source = model.common_extractor(xs)
            z_target = model.common_extractor(xt)
            z_unlabeled_test = model.common_extractor(xu)

            pred_source = model.source_regressor(z_source).squeeze(-1)
            pred_target = model.target_regressor(z_target).squeeze(-1)
            pred_all = model.all_regressor(
                torch.cat([z_source, z_target], dim=0)
            ).squeeze(-1)

            loss_source_regression = regression_loss(pred_source, ys)
            loss_target_regression = regression_loss(pred_target, yt)
            loss_all_regression = regression_loss(
                pred_all, torch.cat([ys, yt], dim=0)
            )

            source_logits = model.source_discriminator(
                reverse_gradient(z_source, args.grl_strength)
            )
            target_features = torch.cat([z_target, z_unlabeled_test], dim=0)
            target_domain_ids = torch.cat(
                [
                    target_ids,
                    torch.full_like(test_ids, len(target_train_domains)),
                ],
                dim=0,
            )
            target_logits = model.target_discriminator(
                reverse_gradient(target_features, args.grl_strength)
            )
            loss_source_domain = F.cross_entropy(source_logits, source_ids)
            loss_target_domain = F.cross_entropy(
                target_logits, target_domain_ids
            )

            loss_mmd = multi_kernel_mmd(
                z_source, torch.cat([z_target, z_unlabeled_test], dim=0)
            )
            loss_conditional = conditional_mmd(
                z_source, ys, z_target, yt, args.split
            )

            loss = (
                loss_source_regression
                + loss_target_regression
                + loss_all_regression
                + args.domain_weight * (loss_source_domain + loss_target_domain)
                + args.mmd_weight * loss_mmd
                + args.cmmd_weight * loss_conditional
            )
            loss.backward()
            optimizer.step()
            running_loss += float(loss.detach().cpu())

        if args.verbose:
            print(
                f"  epoch {epoch + 1:02d}/{args.epochs}: "
                f"loss={running_loss / steps:.5f}"
            )
    model.eval()
    return model, scaler


@torch.no_grad()
def embed_in_batches(
    model: CS2DA, X: np.ndarray, device: torch.device, batch_size: int
) -> torch.Tensor:
    pieces = []
    for start in range(0, len(X), batch_size):
        batch = torch.from_numpy(X[start:start + batch_size]).to(device)
        pieces.append(model.common_extractor(batch))
    return torch.cat(pieces, dim=0)


@torch.no_grad()
def predict_in_batches(
    model: CS2DA,
    X: np.ndarray,
    device: torch.device,
    batch_size: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    z = embed_in_batches(model, X, device, batch_size)
    source = model.source_regressor(z).squeeze(-1).cpu().numpy()
    target = model.target_regressor(z).squeeze(-1).cpu().numpy()
    all_model = model.all_regressor(z).squeeze(-1).cpu().numpy()
    return z.cpu().numpy(), source, target, all_model


def sample_rows(
    X: np.ndarray, count: int, rng: np.random.Generator
) -> np.ndarray:
    if len(X) <= count:
        return X
    ids = rng.choice(len(X), size=count, replace=False)
    return X[ids]


def choose_fusion(
    model: CS2DA,
    source_domains: list[Domain],
    target_domains: list[Domain],
    test_X: np.ndarray,
    scaler: StandardScaler,
    args: argparse.Namespace,
    rng: np.random.Generator,
    device: torch.device,
) -> tuple[dict[str, np.ndarray], np.ndarray]:
    Xs = np.concatenate([d.X for d in source_domains])
    Xt = np.concatenate([d.X for d in target_domains])
    Xs = scaler.transform(Xs).astype(np.float32)
    Xt = scaler.transform(Xt).astype(np.float32)
    Xtest = scaler.transform(test_X).astype(np.float32)

    z_test, pred_source, pred_target, pred_all = predict_in_batches(
        model, Xtest, device, args.batch_size
    )
    z_source = embed_in_batches(
        model, Xs, device, args.batch_size
    ).cpu().numpy()
    z_target = embed_in_batches(
        model, Xt, device, args.batch_size
    ).cpu().numpy()

    z_source_s = sample_rows(z_source, args.mmd_sample_size, rng)
    z_target_s = sample_rows(z_target, args.mmd_sample_size, rng)
    z_test_s = sample_rows(z_test, args.mmd_sample_size, rng)
    pooled = torch.from_numpy(
        np.concatenate([z_source_s, z_target_s, z_test_s]).astype(np.float32)
    ).to(device)
    d2 = torch.cdist(pooled, pooled).square()
    positive = d2[d2 > 0]
    bandwidth = (
        torch.sqrt(positive.median().clamp_min(1e-8))
        if positive.numel()
        else torch.ones((), device=device)
    )

    distances = np.asarray([
        float(multi_kernel_mmd(
            torch.from_numpy(z_source_s).to(device),
            torch.from_numpy(z_test_s).to(device),
            bandwidth=bandwidth,
        ).cpu()),
        float(multi_kernel_mmd(
            torch.from_numpy(z_target_s).to(device),
            torch.from_numpy(z_test_s).to(device),
            bandwidth=bandwidth,
        ).cpu()),
        float(multi_kernel_mmd(
            torch.from_numpy(np.concatenate([z_source_s, z_target_s])).to(device),
            torch.from_numpy(z_test_s).to(device),
            bandwidth=bandwidth,
        ).cpu()),
    ])
    distances = np.maximum(distances, 1e-12)
    predictions = np.stack([pred_source, pred_target, pred_all], axis=0)
    inv = 1.0 / distances
    proportion_weights = inv / inv.sum()
    softmax_logits = inv - inv.max()
    softmax_weights = np.exp(softmax_logits)
    softmax_weights /= softmax_weights.sum()

    output = {
        "Source Only": pred_source,
        "Target Only": pred_target,
        "All": pred_all,
        "Sum": predictions.sum(axis=0),
        "Max": predictions[int(np.argmin(distances))],
        "Proportion": (proportion_weights[:, None] * predictions).sum(axis=0),
        "SoftMax": (softmax_weights[:, None] * predictions).sum(axis=0),
    }
    return output, distances


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[float, float]:
    rmse = float(np.sqrt(np.mean(np.square(y_true - y_pred))))
    if len(y_true) < 2 or np.std(y_true) == 0 or np.std(y_pred) == 0:
        correlation = float("nan")
    else:
        correlation = float(pearsonr(y_true, y_pred).statistic)
    return correlation, rmse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features-dir", type=Path, default=DEFAULT_FEATURES)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--steps-per-epoch", type=int, default=0)
    parser.add_argument("--width", type=int, default=64)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--split", type=int, default=5)
    parser.add_argument("--grl-strength", type=float, default=1.0)
    parser.add_argument("--domain-weight", type=float, default=1.0)
    parser.add_argument("--mmd-weight", type=float, default=1.0)
    parser.add_argument("--cmmd-weight", type=float, default=1.0)
    parser.add_argument("--mmd-sample-size", type=int, default=512)
    parser.add_argument("--max-folds", type=int, default=14)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 2 or args.max_folds < 1:
        parser.error("epochs, batch-size, and max-folds must be positive")
    return args


def main() -> None:
    args = parse_args()
    features_dir = args.features_dir.expanduser().resolve()
    results_dir = args.results_dir.expanduser().resolve()
    if not features_dir.is_dir():
        raise FileNotFoundError(
            f"Feature folder not found: {features_dir}. "
            "Run src/prepare_features.py first."
        )
    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable")
    device = torch.device(
        "cuda" if args.device == "cuda" or (
            args.device == "auto" and torch.cuda.is_available()
        ) else "cpu"
    )
    torch.set_num_threads(max(1, args.threads))

    source_domains = load_domains(features_dir, "lab", 20)
    target_domains = load_domains(features_dir, "real", 14)
    folds = target_domains[:args.max_folds]
    results_dir.mkdir(parents=True, exist_ok=True)
    metadata = {
        "features_dir": str(features_dir),
        "device": str(device),
        "seed": args.seed,
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "steps_per_epoch": args.steps_per_epoch,
        "width": args.width,
        "depth": args.depth,
        "dropout": args.dropout,
        "learning_rate": args.learning_rate,
        "weight_decay": args.weight_decay,
        "split": args.split,
        "grl_strength": args.grl_strength,
        "domain_weight": args.domain_weight,
        "mmd_weight": args.mmd_weight,
        "cmmd_weight": args.cmmd_weight,
        "max_folds": args.max_folds,
        "threads": args.threads,
        "test_labels_used_during_training": False,
        "held_out_test_eeg_used_for_target_domain_discriminator": True,
    }
    (results_dir / "cs2da_run_config.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    detail_rows = []
    detail_path = results_dir / "cs2da_loso_by_subject.csv"
    started = time.time()
    for fold_number, test_domain in enumerate(folds, start=1):
        train_targets = [
            d for d in target_domains if d.subject != test_domain.subject
        ]
        seed = args.seed + fold_number - 1
        print(
            f"Fold {fold_number}/{len(folds)} — sujet real {test_domain.subject}; "
            f"source lab={len(source_domains)}, target entraînement={len(train_targets)}, "
            f"cible test={len(test_domain.X)} fenêtres; device={device}",
            flush=True,
        )
        model, scaler = train_fold(
            source_domains,
            train_targets,
            test_domain.X,
            args,
            seed,
            device,
        )
        rng = np.random.default_rng(seed + 50000)
        fold_predictions, distances = choose_fusion(
            model,
            source_domains,
            train_targets,
            test_domain.X,
            scaler,
            args,
            rng,
            device,
        )
        for method, prediction in fold_predictions.items():
            correlation, rmse = metrics(test_domain.y, prediction)
            detail_rows.append({
                "subject": test_domain.subject,
                "method": method,
                "PCC": correlation,
                "RMSE": rmse,
                "n_windows": len(test_domain.y),
                "mmd_source_test": distances[0],
                "mmd_target_test": distances[1],
                "mmd_all_test": distances[2],
            })

        # Persist completed folds so a long CPU run remains useful if stopped.
        with detail_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(detail_rows[0].keys()))
            writer.writeheader()
            writer.writerows(detail_rows)
        fold_max = min(
            zip(["Source Only", "Target Only", "All"], distances),
            key=lambda item: item[1],
        )[0]
        print(
            f"  fusion Max sélectionne {fold_max}; "
            f"durée cumulée {time.time() - started:.1f} s",
            flush=True,
        )

    fields = list(detail_rows[0].keys())
    with detail_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(detail_rows)

    summary_rows = []
    for method in dict.fromkeys(row["method"] for row in detail_rows):
        rows = [r for r in detail_rows if r["method"] == method]
        pccs = np.asarray([r["PCC"] for r in rows], dtype=float)
        rmses = np.asarray([r["RMSE"] for r in rows], dtype=float)
        summary_rows.append({
            "method": method,
            "subjects": len(rows),
            "PCC_mean": float(np.nanmean(pccs)),
            "PCC_std": float(np.nanstd(pccs, ddof=1)) if len(rows) > 1 else 0.0,
            "RMSE_mean": float(np.nanmean(rmses)),
            "RMSE_std": float(np.nanstd(rmses, ddof=1)) if len(rows) > 1 else 0.0,
        })
    summary_path = results_dir / "cs2da_loso_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"\nPer-subject results: {detail_path}")
    print(f"Mean and standard deviation: {summary_path}")
    for row in summary_rows:
        print(
            f"{row['method']:12s} PCC={row['PCC_mean']:.4f} "
            f"({row['PCC_std']:.4f}) | RMSE={row['RMSE_mean']:.4f} "
            f"({row['RMSE_std']:.4f})"
        )


if __name__ == "__main__":
    main()
