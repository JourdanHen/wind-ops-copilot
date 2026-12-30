"""Camada 2 — Motor NBM (Autoencoder, PCA Conformal, Isolation Forest) e Benchmark CARE Score."""

from wind_ops_copilot.detection.care_score import CAREScorer, calculate_criticality
from wind_ops_copilot.detection.nbm_model import (
    AutoencoderNBM,
    ConformalPCANBM,
    IsolationForestNBM,
    split_conformal_threshold,
)

__all__ = [
    "AutoencoderNBM",
    "CAREScorer",
    "ConformalPCANBM",
    "IsolationForestNBM",
    "calculate_criticality",
    "split_conformal_threshold",
]
