"""Simulador causal de telemetria SCADA em passos de 10 minutos (Camada 1)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass

import pandas as pd

from wind_ops_copilot.replay.loader import CareEventSplit
from wind_ops_copilot.replay.preprocessor import ScadaPreprocessor, audit_scada_quality
from wind_ops_copilot.schemas import ScadaQualityStatus


@dataclass(frozen=True)
class ScadaTelemetryStep:
    """Um passo causal de telemetria (10 min) emitido pelo simulador SCADA."""

    wind_farm: str
    event_id: int
    asset_id: int
    step_index: int
    timestamp: pd.Timestamp
    status_type_id: int
    train_test: str
    is_in_event_window: bool
    raw_sensors: dict[str, float | None]
    scaled_features: dict[str, float]
    quality_status: ScadaQualityStatus


class ScadaReplayEngine:
    """Reprodutor estritamente causal de telemetria SCADA para eventos do CARE to Compare v6.

    Garante zero *look-ahead*: o passo `t` só enxerga observações `<= t` e usa o
    `ScadaPreprocessor` ajustado exclusivamente sobre `split.fit_df`.
    """

    def __init__(
        self,
        split: CareEventSplit,
        preprocessor: ScadaPreprocessor | None = None,
        quality_window_steps: int = 18,
    ) -> None:
        self.split = split
        self.preprocessor = preprocessor or ScadaPreprocessor(
            farm_spec=split.farm_spec,
            sensor_columns=split.sensor_columns,
        ).fit(split.fit_df)
        self.quality_window_steps = max(2, int(quality_window_steps))

    def _build_replay_frame(self, warmup_steps: int = 0) -> pd.DataFrame:
        pred = self.split.prediction_df.copy()
        pred["train_test"] = "prediction"
        if warmup_steps > 0 and not self.split.calibration_df.empty:
            tail = self.split.calibration_df.tail(warmup_steps).copy()
            tail["train_test"] = "calibration"
            frame = pd.concat([tail, pred], ignore_index=True)
        else:
            frame = pred.reset_index(drop=True)
        return frame

    def iter_steps(
        self,
        warmup_steps: int = 0,
        start_before_event_hours: float | None = None,
        max_steps: int | None = None,
    ) -> Iterator[ScadaTelemetryStep]:
        """Itera passo a passo (10 min) em ordem estritamente crescente de timestamp."""
        frame = self._build_replay_frame(warmup_steps=warmup_steps)

        if start_before_event_hours is not None and self.split.meta.event_label == "anomaly":
            cutoff = self.split.meta.event_start - pd.Timedelta(hours=float(start_before_event_hours))
            sliced = frame[frame["time_stamp"] >= cutoff]
            if not sliced.empty:
                frame = sliced.reset_index(drop=True)

        if max_steps is not None:
            frame = frame.iloc[:max_steps].reset_index(drop=True)

        scaled_df = self.preprocessor.transform(frame)
        raw_cols = self.preprocessor.kept_raw_columns_
        meta = self.split.meta

        for idx in range(len(frame)):
            row = frame.iloc[idx]
            ts = pd.Timestamp(row["time_stamp"])
            win_start = max(0, idx - self.quality_window_steps + 1)
            q_status = audit_scada_quality(
                frame.iloc[win_start : idx + 1],
                sensor_columns=raw_cols,
            )
            raw_dict = {
                c: (None if pd.isna(row[c]) else float(row[c]))
                for c in raw_cols
            }
            scaled_dict = {
                c: float(scaled_df.iloc[idx][c])
                for c in self.preprocessor.feature_names_out_
            }
            in_event = (
                meta.event_label == "anomaly"
                and meta.event_start <= ts <= meta.event_end
            )
            yield ScadaTelemetryStep(
                wind_farm=meta.wind_farm,
                event_id=meta.event_id,
                asset_id=int(row["asset_id"]),
                step_index=idx,
                timestamp=ts,
                status_type_id=int(row["status_type_id"]),
                train_test=str(row["train_test"]),
                is_in_event_window=bool(in_event),
                raw_sensors=raw_dict,
                scaled_features=scaled_dict,
                quality_status=q_status,
            )

    async def aiter_steps(
        self,
        speed_multiplier: float = 1000.0,
        pause_event: asyncio.Event | None = None,
        warmup_steps: int = 0,
        start_before_event_hours: float | None = None,
        max_steps: int | None = None,
    ) -> AsyncIterator[ScadaTelemetryStep]:
        """Versão assíncrona para streaming SSE no FastAPI (suporta pausa e velocidade)."""
        delay_seconds = 0.0 if speed_multiplier <= 0 else min(1.0, 10.0 / float(speed_multiplier))
        for step in self.iter_steps(
            warmup_steps=warmup_steps,
            start_before_event_hours=start_before_event_hours,
            max_steps=max_steps,
        ):
            if pause_event is not None:
                await pause_event.wait()
            yield step
            if delay_seconds > 0:
                await asyncio.sleep(delay_seconds)
