"""Testes unitários e anti-leakage do Marco M1 (Camada 1 — Replay, Loader e Preprocessor)."""

from __future__ import annotations

import asyncio

import numpy as np
import pandas as pd

from wind_ops_copilot.registry import load_registry
from wind_ops_copilot.replay import (
    ScadaPreprocessor,
    ScadaReplayEngine,
    audit_scada_quality,
    load_event_catalog,
    load_event_chronological_split,
)


def test_chronological_split_is_strictly_ordered_and_leak_free() -> None:
    reg = load_registry()
    catalog = load_event_catalog(wind_farm="A", registry=reg, prefer_samples=True)
    assert len(catalog) == 22

    for event_id in (25, 72, 0, 22, 68):
        split = load_event_chronological_split(
            event_id=event_id,
            wind_farm="A",
            registry=reg,
            prefer_samples=True,
            fit_ratio=0.80,
        )
        assert not split.fit_df.empty
        assert not split.calibration_df.empty
        assert not split.prediction_df.empty

        # Ordem cronológica estrita: fit < calibration < prediction
        assert split.fit_df["time_stamp"].max() < split.calibration_df["time_stamp"].min()
        assert split.calibration_df["time_stamp"].max() < split.prediction_df["time_stamp"].min()

        # Apenas status normais {0, 2} entram no treino e calibração
        allowed = set(split.farm_spec.train_normal_status_ids)
        assert set(split.fit_df["status_type_id"].unique()).issubset(allowed)
        assert set(split.calibration_df["status_type_id"].unique()).issubset(allowed)

        # Wind Farm A: ignore_normal_index_in_eval=True -> máscara toda True na avaliação
        assert bool(split.prediction_normal_mask.all())

        # Nenhuma coluna de metadado vaza para sensor_columns
        assert set(split.sensor_columns).isdisjoint(set(reg.metadata_columns))


def test_preprocessor_angle_wrapping_and_zero_prediction_leakage() -> None:
    reg = load_registry()
    wfa = reg.wind_farms["A"]

    # 0° e 360° devem produzir vetor transformado idêntico (distância euclidiana 0)
    fit_df = pd.DataFrame(
        {
            "sensor_5_avg": [0.0, 90.0, 180.0, 270.0, 45.0, 315.0],
            "sensor_11_avg": [50.0, 52.0, 51.0, 53.0, 50.5, 51.5],
        }
    )
    prep = ScadaPreprocessor(
        farm_spec=wfa,
        sensor_columns=["sensor_5_avg", "sensor_11_avg"],
    ).fit(fit_df)

    assert "sensor_5_avg__sin" in prep.feature_names_out_
    assert "sensor_5_avg__cos" in prep.feature_names_out_
    assert "sensor_5_avg" not in prep.feature_names_out_

    probe = pd.DataFrame(
        {
            "sensor_5_avg": [0.0, 360.0],
            "sensor_11_avg": [51.0, 51.0],
        }
    )
    out = prep.transform(probe)
    dist = float(np.linalg.norm(out.iloc[0].to_numpy() - out.iloc[1].to_numpy()))
    assert dist < 1e-12

    # Injetar spikes absurdos em prediction_df não altera parâmetros aprendidos em fit_df
    mean_before = prep.means_.copy()
    std_before = prep.stds_.copy()
    spike_df = pd.DataFrame({"sensor_5_avg": [720.0], "sensor_11_avg": [99999.0]})
    transformed_spike = prep.transform(spike_df)
    assert np.all(np.isfinite(transformed_spike.to_numpy()))
    assert prep.means_.equals(mean_before)
    assert prep.stds_.equals(std_before)


def test_audit_scada_quality_catches_issues_and_frozen_sensors() -> None:
    df = pd.DataFrame(
        {
            "sensor_11_avg": [50.0, 51.0, 52.0, 53.0],
            "sensor_99_avg": [10.0, 10.0, 10.0, 10.0],  # Frozen
            "sensor_31_avg": [10.0, 12.0, 11.0, 13.0],
            "sensor_31_min": [15.0, 15.0, 15.0, 15.0],  # Issue 2: min > avg
            "sensor_31_max": [8.0, 8.0, 8.0, 8.0],      # Issue 3: max < avg
            "sensor_31_std": [99.0, 99.0, 99.0, 99.0],  # Issue 1: std > (max-min)/2
        }
    )
    status = audit_scada_quality(df, sensor_columns=["sensor_11_avg", "sensor_99_avg", "sensor_31_avg"])
    assert "sensor_99_avg" in status.frozen_sensors
    assert "sensor_31" in status.minmaxstd_inconsistent_sensors
    assert status.is_telemetry_reliable is True


def test_replay_engine_streams_causally_sync_and_async() -> None:
    reg = load_registry()
    for event_id in (25, 72, 0, 22, 68):
        split = load_event_chronological_split(
            event_id=event_id,
            wind_farm="A",
            registry=reg,
            prefer_samples=True,
        )
        engine = ScadaReplayEngine(split=split)
        steps = list(engine.iter_steps(warmup_steps=6, max_steps=20))
        assert len(steps) == 20
        timestamps = [s.timestamp for s in steps]
        assert timestamps == sorted(timestamps)
        assert len(set(timestamps)) == len(timestamps)
        for s in steps:
            assert all(np.isfinite(v) for v in s.scaled_features.values())

    # Smoke test assíncrono (usado pelo SSE no FastAPI em M5)
    split_gbx = load_event_chronological_split(event_id=72, wind_farm="A", registry=reg, prefer_samples=True)
    engine_gbx = ScadaReplayEngine(split=split_gbx)

    async def _collect() -> int:
        count = 0
        async for _ in engine_gbx.aiter_steps(speed_multiplier=0.0, max_steps=5):
            count += 1
        return count

    assert asyncio.run(_collect()) == 5
