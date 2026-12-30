"""Camada 4A — API REST & Streaming SSE (FastAPI) do Wind Ops Copilot."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from wind_ops_copilot.agent import HybridFmeaIndex, WindOpsCopilot
from wind_ops_copilot.detection import ArcanaExplainer, AutoencoderNBM, ISA182AlarmGate
from wind_ops_copilot.registry import WindOpsRegistry, load_registry
from wind_ops_copilot.replay import (
    ScadaPreprocessor,
    audit_scada_quality,
    load_event_chronological_split,
)
from wind_ops_copilot.schemas import CopilotDiagnosticReport, NbmDetectionResult

REPO_ROOT = Path(__file__).resolve().parents[3]
BENCHMARK_PATH = REPO_ROOT / "models" / "care_benchmark_wfa.json"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"

# Sensores térmicos/operacionais exibidos na curva temporal de cada subsistema
_PLOT_SENSORS_BY_SUBSYSTEM: dict[str, list[str]] = {
    "GEARBOX": ["sensor_11_avg", "sensor_12_avg", "sensor_0_avg", "power_30_avg"],
    "GENERATOR_BEARING": ["sensor_13_avg", "sensor_14_avg", "sensor_0_avg", "power_30_avg"],
    "HYDRAULIC_GROUP": ["sensor_41_avg", "sensor_43_avg", "sensor_0_avg", "power_30_avg"],
    "TRANSFORMER": ["sensor_38_avg", "sensor_39_avg", "sensor_40_avg", "power_30_avg"],
    "NORMAL": ["sensor_11_avg", "sensor_13_avg", "sensor_41_avg", "power_30_avg"],
}


class WindOpsRuntime:
    """Mantém registry, Hybrid RAG, Copiloto e cache de cenários canônicos em memória."""

    def __init__(self) -> None:
        self.registry: WindOpsRegistry = load_registry()
        self.fmea_index: HybridFmeaIndex = HybridFmeaIndex()
        self.copilot: WindOpsCopilot = WindOpsCopilot(
            registry=self.registry,
            fmea_index=self.fmea_index,
            use_llm=False,
        )
        self._timeline_cache: dict[int, dict[str, Any]] = {}

    def canonical_scenarios(self) -> list[dict[str, Any]]:
        order = ["GEARBOX", "GENERATOR_BEARING", "HYDRAULIC_GROUP", "TRANSFORMER", "NORMAL"]
        items: list[dict[str, Any]] = []
        for sub_key in order:
            spec = self.registry.subsystems.get(sub_key)
            if spec is None or spec.demo_sample_event_id is None:
                continue
            items.append(
                {
                    "event_id": int(spec.demo_sample_event_id),
                    "subsystem_key": spec.key,
                    "subsystem_name_pt": spec.name_pt,
                    "rds_pp_code": spec.rds_pp_code,
                    "default_severity": spec.default_severity,
                    "event_label": "normal" if spec.key == "NORMAL" else "anomaly",
                    "avoided_replacement_eur": float(spec.om_benchmark_eur.get("major_replacement", 0.0)),
                    "fmea_file": spec.fmea_file,
                }
            )
        return items

    def get_scenario_timeline(self, event_id: int) -> dict[str, Any]:
        if event_id in self._timeline_cache:
            return self._timeline_cache[event_id]

        try:
            split = load_event_chronological_split(
                event_id=event_id,
                wind_farm="A",
                registry=self.registry,
                prefer_samples=True,
            )
        except (KeyError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=f"Cenário event_id={event_id} não encontrado.") from exc

        prep = ScadaPreprocessor(split.farm_spec, split.sensor_columns).fit(split.fit_df)
        x_fit = prep.transform(split.fit_df).to_numpy()
        x_cal = prep.transform(split.calibration_df).to_numpy()
        x_pred = prep.transform(split.prediction_df).to_numpy()

        ae = AutoencoderNBM(
            hidden_dim=32,
            latent_dim=12,
            alpha=0.03,
            max_epochs=20,
            patience=5,
            batch_size=64,
            score_metric="rmse",
            random_state=42,
        ).fit(x_fit, x_cal)

        scores = ae.score(x_pred)
        flags = scores > ae.threshold_
        gate = ISA182AlarmGate.from_registry(self.registry)

        import pandas as pd

        pred_idx = pd.Index(split.prediction_df["time_stamp"])
        flag_series = pd.Series(flags, index=pred_idx)
        norm_series = pd.Series(
            split.prediction_normal_mask.to_numpy(dtype=bool),
            index=pred_idx,
        )
        gate_df = gate.evaluate_series(flag_series, normal_idx=norm_series)
        quality = audit_scada_quality(split.prediction_df, split.sensor_columns)

        # Seleciona janela representativa para ARCANA (pico de score na janela real do evento)
        pred_df = split.prediction_df.reset_index(drop=True)
        in_event = (pred_df["time_stamp"] >= split.meta.event_start) & (
            pred_df["time_stamp"] <= split.meta.event_end
        )
        candidate_pos = np.where(in_event.to_numpy())[0]
        if len(candidate_pos) == 0:
            candidate_pos = np.arange(len(pred_df))
        peak_pos = int(candidate_pos[int(np.argmax(scores[candidate_pos]))])
        win_start = max(0, peak_pos - 23)
        win_end = peak_pos + 1

        explainer = ArcanaExplainer(ae, alpha=0.80, num_iter=200)
        attributions, inferred_sub, raw_imp = explainer.explain_window(
            x_scaled=x_pred[win_start:win_end],
            preprocessor=prep,
            raw_window_df=pred_df.iloc[win_start:win_end],
            feature_descriptions=split.feature_descriptions,
            registry=self.registry,
            top_k=6,
        )

        # Comparativo lado a lado ARCANA vs. Erro Bruto para o gráfico da UI
        arcana_comparison = [
            {
                "sensor_name": a.sensor_name,
                "description": a.description,
                "unit": a.unit,
                "arcana_pct": round(a.arcana_importance * 100.0, 2),
                "raw_error_pct": round(raw_imp.get(a.sensor_name, 0.0) * 100.0, 2),
                "observed_value": a.observed_value,
                "expected_normal_value": a.expected_normal_value,
                "thermal_delta_vs_ambient": a.thermal_delta_vs_ambient,
                "trend_per_day": a.trend_per_day,
            }
            for a in attributions
        ]

        # Constrói NbmDetectionResult no instante de maior criticidade (ou pico do evento)
        max_crit_pos = int(np.argmax(gate_df["criticality"].to_numpy()))
        eval_pos = max_crit_pos if int(gate_df["criticality"].iloc[max_crit_pos]) > 0 else peak_pos
        eval_row = pred_df.iloc[eval_pos]
        eval_gate = gate_df.iloc[eval_pos]

        effective_sub = (
            "NORMAL"
            if split.meta.event_label == "normal" and str(eval_gate["alarm_state"]) == "NORMAL"
            else (split.meta.subsystem_key if split.meta.subsystem_key != "NORMAL" else inferred_sub)
        )
        lead_days: float | None = None
        if split.meta.event_label == "anomaly":
            delta_s = (split.meta.event_end - eval_row["time_stamp"]).total_seconds()
            lead_days = round(max(0.0, delta_s / 86400.0), 2)

        detection = NbmDetectionResult(
            wind_farm="A",
            asset_id=split.meta.asset_id,
            event_id=split.meta.event_id,
            timestamp=eval_row["time_stamp"].to_pydatetime(),
            status_type_id=int(eval_row["status_type_id"]),
            anomaly_score=round(float(scores[eval_pos]), 4),
            threshold=round(float(ae.threshold_), 4),
            is_point_anomaly=bool(flags[eval_pos]),
            criticality=int(eval_gate["criticality"]),
            alarm_state=str(eval_gate["alarm_state"]),  # type: ignore[arg-type]
            alarm_just_confirmed=bool(eval_gate["alarm_just_confirmed"]),
            inferred_subsystem_key=effective_sub,
            scada_quality=quality,
            top_arcana_sensors=attributions[:5],
        )
        report = self.copilot.diagnose(detection, estimated_earliness_days=lead_days)

        # Seleciona até 320 pontos preservando início, pico e fim para renderização fluida em SVG
        plot_cols = [
            c
            for c in _PLOT_SENSORS_BY_SUBSYSTEM.get(split.meta.subsystem_key, _PLOT_SENSORS_BY_SUBSYSTEM["NORMAL"])
            if c in pred_df.columns
        ]
        n_rows = len(pred_df)
        stride = max(1, n_rows // 300)
        indices = sorted(set(range(0, n_rows, stride)) | {0, n_rows - 1, peak_pos, eval_pos})

        points: list[dict[str, Any]] = []
        for idx in indices:
            row = pred_df.iloc[idx]
            g = gate_df.iloc[idx]
            ts = row["time_stamp"]
            sensors_payload = {
                col: (round(float(row[col]), 2) if pd.notna(row[col]) else None)
                for col in plot_cols
            }
            points.append(
                {
                    "step": idx,
                    "timestamp": ts.isoformat(),
                    "in_event_window": bool(split.meta.event_start <= ts <= split.meta.event_end),
                    "status_type_id": int(row["status_type_id"]),
                    "anomaly_score": round(float(scores[idx]), 4),
                    "is_point_anomaly": bool(flags[idx]),
                    "criticality": int(g["criticality"]),
                    "alarm_state": str(g["alarm_state"]),
                    "sensors": sensors_payload,
                }
            )

        sensor_labels = {
            col: split.readable_name_map.get(col, col)
            for col in plot_cols
        }

        payload = {
            "meta": {
                "wind_farm": "A",
                "event_id": split.meta.event_id,
                "asset_id": split.meta.asset_id,
                "event_label": split.meta.event_label,
                "subsystem_key": split.meta.subsystem_key,
                "event_description": split.meta.event_description,
                "event_start": split.meta.event_start.isoformat(),
                "event_end": split.meta.event_end.isoformat(),
                "total_steps": n_rows,
                "pre_fault_index": next(
                    (i for i, p in enumerate(points) if p["in_event_window"]),
                    max(0, len(points) // 2),
                ),
            },
            "thresholds": {
                "anomaly_score": round(float(ae.threshold_), 4),
                "pre_warning_criticality": gate.pre_warning_criticality,
                "confirmed_alarm_criticality": gate.confirmed_alarm_criticality,
                "clear_hysteresis_criticality": gate.clear_hysteresis_criticality,
            },
            "telemetry_sensors": sensor_labels,
            "points": points,
            "arcana_comparison": arcana_comparison,
            "scada_quality": quality.model_dump(mode="json"),
            "report": report.model_dump(mode="json"),
        }
        self._timeline_cache[event_id] = payload
        return payload


runtime = WindOpsRuntime()

app = FastAPI(
    title="Wind Ops Copilot API",
    version="1.0.0",
    description="API de Detecção Precoce (NBM + ARCANA + CARE Score) e Copiloto O&M Eólico.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def get_health() -> dict[str, Any]:
    care_score: float | None = None
    if BENCHMARK_PATH.exists():
        bench = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
        care_score = bench.get("models", {}).get("autoencoder_rmse", {}).get("summary", {}).get("care_score")
    return {
        "status": "ok",
        "dataset": f"{runtime.registry.dataset_name} v{runtime.registry.dataset_version}",
        "active_wind_farms": list(runtime.registry.active_wind_farms.keys()),
        "active_subsystems": list(runtime.registry.active_subsystems.keys()),
        "care_score_wfa": care_score,
    }


@app.get("/api/benchmark")
def get_benchmark() -> dict[str, Any]:
    if not BENCHMARK_PATH.exists():
        raise HTTPException(status_code=404, detail="Arquivo models/care_benchmark_wfa.json não encontrado.")
    return json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))


@app.get("/api/scenarios")
def get_scenarios() -> dict[str, Any]:
    return {"wind_farm": "A", "scenarios": runtime.canonical_scenarios()}


@app.get("/api/scenarios/{event_id}/timeline")
def get_scenario_timeline(event_id: int) -> dict[str, Any]:
    return runtime.get_scenario_timeline(event_id)


@app.get("/api/fmea/{doc_id}")
def get_fmea_document(doc_id: str) -> dict[str, Any]:
    normalized = doc_id.strip().upper()
    try:
        markdown = runtime.fmea_index.get_document_markdown(normalized)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"FMEA {normalized} não encontrado.") from exc
    meta = next((d for d in runtime.fmea_index.list_documents() if d["doc_id"] == normalized), {})
    return {"doc_id": normalized, "meta": meta, "markdown": markdown}


@app.post("/api/diagnose", response_model=CopilotDiagnosticReport)
def post_diagnose(detection: NbmDetectionResult) -> CopilotDiagnosticReport:
    return runtime.copilot.diagnose(detection)


@app.get("/api/stream")
async def stream_scenario(
    event_id: int = Query(default=0),
    max_steps: int = Query(default=60, ge=5, le=320),
    delay_ms: int = Query(default=0, ge=0, le=1000),
) -> StreamingResponse:
    timeline = runtime.get_scenario_timeline(event_id)
    points = timeline["points"][:max_steps]

    async def event_generator() -> AsyncGenerator[str, None]:
        for pt in points:
            yield f"event: telemetry\ndata: {json.dumps(pt)}\n\n"
            if delay_ms > 0:
                await asyncio.sleep(delay_ms / 1000.0)
        yield f"event: diagnostic\ndata: {json.dumps(timeline['report'])}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    def serve_frontend() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")
