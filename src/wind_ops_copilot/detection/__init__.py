"""Camada 2: Motor NBM, Benchmark CARE Score, Causa Raiz ARCANA e Gate ISA-18.2."""

from wind_ops_copilot.detection.alarm_gate import AlarmStepDecision, ISA182AlarmGate
from wind_ops_copilot.detection.arcana import ArcanaExplainer
from wind_ops_copilot.detection.care_score import CAREScorer, calculate_criticality
from wind_ops_copilot.detection.nbm_model import (
    AutoencoderNBM,
    ConformalPCANBM,
    IsolationForestNBM,
    split_conformal_threshold,
)

__all__ = [
    "AlarmStepDecision",
    "ArcanaExplainer",
    "AutoencoderNBM",
    "CAREScorer",
    "ConformalPCANBM",
    "ISA182AlarmGate",
    "IsolationForestNBM",
    "calculate_criticality",
    "split_conformal_threshold",
]
