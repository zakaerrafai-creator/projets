"""Core CS2DA networks and distribution-alignment losses."""

from __future__ import annotations

import torch
from torch import nn
from torch.autograd import Function


class _GradientReversal(Function):
    @staticmethod
    def forward(ctx, features: torch.Tensor, strength: float) -> torch.Tensor:
        ctx.strength = strength
        return features.view_as(features)

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        return -ctx.strength * grad_output, None


def reverse_gradient(features: torch.Tensor, strength: float = 1.0) -> torch.Tensor:
    return _GradientReversal.apply(features, strength)


def mlp(
    input_size: int,
    output_size: int,
    width: int,
    depth: int,
    dropout: float,
) -> nn.Sequential:
    layers: list[nn.Module] = []
    current_size = input_size
    for _ in range(depth):
        layers.extend([
            nn.Linear(current_size, width),
            nn.ReLU(),
            nn.Dropout(dropout),
        ])
        current_size = width
    layers.append(nn.Linear(current_size, output_size))
    return nn.Sequential(*layers)


class CS2DA(nn.Module):
    """Shared common extractor with source/target adversaries and regressors."""

    def __init__(
        self,
        input_size: int,
        source_domains: int,
        target_domains_with_test: int,
        width: int = 64,
        depth: int = 2,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.feature_size = width
        self.common_extractor = mlp(input_size, width, width, depth, dropout)
        self.source_discriminator = mlp(
            width, source_domains, width, depth, dropout
        )
        self.target_discriminator = mlp(
            width, target_domains_with_test, width, depth, dropout
        )
        self.source_regressor = mlp(width, 1, width, depth, dropout)
        self.target_regressor = mlp(width, 1, width, depth, dropout)
        self.all_regressor = mlp(width, 1, width, depth, dropout)

    def regress(
        self, features: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        common = self.common_extractor(features)
        return (
            common,
            self.source_regressor(common).squeeze(-1),
            self.target_regressor(common).squeeze(-1),
            self.all_regressor(common).squeeze(-1),
        )


def _multi_rbf_blocks(
    x: torch.Tensor,
    y: torch.Tensor,
    bandwidth: torch.Tensor | None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    joined = torch.cat([x, y], dim=0)
    distances = torch.cdist(joined, joined, p=2).square()
    if bandwidth is None:
        positive = distances[distances > 0]
        if positive.numel() == 0:
            scale = torch.ones((), device=x.device, dtype=x.dtype)
        else:
            scale = torch.sqrt(positive.median().detach().clamp_min(1e-8))
    else:
        scale = bandwidth

    kernel = torch.stack([
        torch.exp(-distances / (2.0 * (scale * multiplier).square()))
        for multiplier in (0.5, 1.0, 2.0, 4.0, 8.0)
    ], dim=0).mean(dim=0)
    n_x = len(x)
    return kernel[:n_x, :n_x], kernel[n_x:, n_x:], kernel[:n_x, n_x:]


def multi_kernel_mmd(
    x: torch.Tensor,
    y: torch.Tensor,
    bandwidth: torch.Tensor | None = None,
) -> torch.Tensor:
    """Biased multi-RBF MMD; equal kernel weights approximate the MK-MMD."""
    if x.size(0) == 0 or y.size(0) == 0:
        return torch.zeros((), device=x.device, dtype=x.dtype)
    k_xx, k_yy, k_xy = _multi_rbf_blocks(x, y, bandwidth)
    return k_xx.mean() + k_yy.mean() - 2.0 * k_xy.mean()


def conditional_mmd(
    source_features: torch.Tensor,
    source_labels: torch.Tensor,
    target_features: torch.Tensor,
    target_labels: torch.Tensor,
    split: int,
) -> torch.Tensor:
    """Label-aware cross-domain MMD with larger weights for nearby label bins."""
    if split < 2:
        return torch.zeros((), device=source_features.device, dtype=source_features.dtype)

    source_bins = torch.clamp((source_labels * split).long(), 0, split - 1)
    target_bins = torch.clamp((target_labels * split).long(), 0, split - 1)
    k_source, k_target, k_cross = _multi_rbf_blocks(
        source_features, target_features, bandwidth=None
    )
    weighted_loss = torch.zeros(
        (), device=source_features.device, dtype=source_features.dtype
    )
    total_weight = 0.0
    for i in range(split):
        source_mask = source_bins == i
        if source_mask.sum() < 2:
            continue
        for j in range(split):
            target_mask = target_bins == j
            if target_mask.sum() < 2:
                continue
            weight = (split - abs(i - j)) / split
            mmd = (
                k_source[source_mask][:, source_mask].mean()
                + k_target[target_mask][:, target_mask].mean()
                - 2.0 * k_cross[source_mask][:, target_mask].mean()
            )
            weighted_loss = weighted_loss + weight * mmd
            total_weight += weight
    if total_weight == 0:
        return weighted_loss
    return weighted_loss / total_weight
