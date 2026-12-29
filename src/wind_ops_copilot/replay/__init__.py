"""Camada 1 — Loader, Pré-processamento Físico Anti-Leakage e Simulador Causal SCADA (10 min)."""

from wind_ops_copilot.replay.loader import (
    CareEventMetadata,
    CareEventSplit,
    build_readable_column_map,
    load_event_catalog,
    load_event_chronological_split,
    load_event_dataframe,
    load_feature_descriptions,
    resolve_farm_dir,
)
from wind_ops_copilot.replay.preprocessor import ScadaPreprocessor, audit_scada_quality
from wind_ops_copilot.replay.stream import ScadaReplayEngine, ScadaTelemetryStep

__all__ = [
    "CareEventMetadata",
    "CareEventSplit",
    "ScadaPreprocessor",
    "ScadaReplayEngine",
    "ScadaTelemetryStep",
    "audit_scada_quality",
    "build_readable_column_map",
    "load_event_catalog",
    "load_event_chronological_split",
    "load_event_dataframe",
    "load_feature_descriptions",
    "resolve_farm_dir",
]
