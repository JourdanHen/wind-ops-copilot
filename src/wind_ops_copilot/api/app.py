"""Camada 4A — API REST & Streaming SSE (FastAPI) do Wind Ops Copilot."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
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
    load_event_catalog,
    load_event_chronological_split,
)
from wind_ops_copilot.schemas import CopilotDiagnosticReport, NbmDetectionResult

REPO_ROOT = Path(__file__).resolve().parents[3]
BENCHMARK_PATH = REPO_ROOT / "models" / "care_benchmark_wfa.json"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"

# Sensor térmico primário (comparado contra o Esperado Normal pelo Autoencoder) + curvas auxiliares
_PRIMARY_THERMAL_BY_SUBSYSTEM: dict[str, str] = {
    "GEARBOX": "sensor_12_avg",
    "GENERATOR_BEARING": "sensor_13_avg",
    "HYDRAULIC_GROUP": "sensor_41_avg",
    "TRANSFORMER": "sensor_40_avg",
    "CONVERTER_COOLING": "sensor_10_avg",
    "NORMAL": "sensor_12_avg",
}

_PLOT_SENSORS_BY_SUBSYSTEM: dict[str, list[str]] = {
    "GEARBOX": ["sensor_12_avg", "sensor_11_avg", "sensor_0_avg"],
    "GENERATOR_BEARING": ["sensor_13_avg", "sensor_14_avg", "sensor_0_avg"],
    "HYDRAULIC_GROUP": ["sensor_41_avg", "sensor_43_avg", "sensor_0_avg"],
    "TRANSFORMER": ["sensor_40_avg", "sensor_39_avg", "sensor_38_avg"],
    "CONVERTER_COOLING": ["sensor_10_avg", "sensor_21_avg", "sensor_35_avg"],
    "NORMAL": ["sensor_12_avg", "sensor_13_avg", "sensor_0_avg"],
}

_SCADA_DECISION_BY_SUBSYSTEM: dict[str, tuple[str, str]] = {
    "GEARBOX": (
        "Aplicar Derating Preventivo (50–70%) no SCADA + Boroscopia HSS e Óleo ISO 4406",
        "Evita gripamento do eixo rápido e troca da multiplicadora com guindaste (€ 230.000).",
    ),
    "GENERATOR_BEARING": (
        "Programar Parada com LOTO Elétrico + Inspeção de Graxa e Vibração DE/NDE",
        "Proibido relubrificar manualmente em rotação (risco de contaminação e incêndio no estator).",
    ),
    "HYDRAULIC_GROUP": (
        "Agendar Embandeiramento 90° + Rotor Lock e Despressurização Total (0 bar N₂)",
        "Acumuladores mantêm 160–250 bar mesmo com bomba desligada; testar pré-carga N₂ e válvulas.",
    ),
    "TRANSFORMER": (
        "Inspeção Termográfica IR em Janela Oportuna (Pico Sub-Limiar: Crit=8 < 72)",
        "Falha elétrica rápida sem 12 h contínuas no SCADA 10-min; exigir LOTO AT + aterramento 3F.",
    ),
    "CONVERTER_COOLING": (
        "Parada com LOTO BT/MT + Descarga de Capacitores DC e Inspeção do Circuito VCS",
        "Evita perda térmica dos IGBTs e substituição completa do conversor (€ 13.000).",
    ),
    "NORMAL": (
        "Manter Geração Nominal Irrestrita (100% Disponível)",
        "Resíduos térmicos aderentes à curva esperada pelo Autoencoder NBM; zero intervenção de campo.",
    ),
}


class WindOpsRuntime:
    """Mantém registry, Hybrid RAG, Copiloto e cache de cenários das 5 turbinas do WF-A."""

    def __init__(self) -> None:
        self.registry: WindOpsRegistry = load_registry()
        self.fmea_index: HybridFmeaIndex = HybridFmeaIndex()
        self.copilot: WindOpsCopilot = WindOpsCopilot(
            registry=self.registry,
            fmea_index=self.fmea_index,
            use_llm=False,
        )
        self._timeline_cache: dict[tuple[str, int], dict[str, Any]] = {}
        self._benchmark_events: dict[str, dict[int, dict[str, Any]]] = {
            fid: self._load_benchmark_lookup(fid) for fid in ("A", "B", "C")
        }

    @staticmethod
    def _benchmark_path_for(wind_farm: str) -> Path:
        return REPO_ROOT / "models" / f"care_benchmark_wf{wind_farm.lower()}.json"

    @classmethod
    def _load_benchmark_lookup(cls, wind_farm: str) -> dict[int, dict[str, Any]]:
        path = cls._benchmark_path_for(wind_farm)
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        per_ev = data.get("models", {}).get("autoencoder_rmse", {}).get("per_event", [])
        return {int(row["event_id"]): row for row in per_ev}

    def has_local_data(self, wind_farm: str) -> bool:
        raw_dir = REPO_ROOT / self.registry.raw_path / f"Wind Farm {wind_farm}"
        if (raw_dir / "event_info.csv").exists() and (raw_dir / "datasets").exists():
            return True
        if wind_farm == "A":
            samples_dir = REPO_ROOT / self.registry.samples_path
            return (samples_dir / "event_info.csv").exists()
        return False

    def list_farms(self, farm_ids: tuple[str, ...] = ("A", "B", "C")) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for fid in farm_ids:
            spec = self.registry.wind_farms.get(fid)
            if spec is None:
                continue
            out.append(
                {
                    "farm_id": fid,
                    "name": spec.name,
                    "enabled": spec.enabled,
                    "environment": spec.environment,
                    "turbines_count": spec.turbines_count,
                    "datasets_count": spec.datasets_count,
                    "anomaly_events_count": spec.anomaly_events_count,
                    "normal_events_count": spec.normal_events_count,
                    "total_columns": spec.total_columns,
                    "prefer_avg_statistics_only": spec.prefer_avg_statistics_only,
                    "ignore_normal_index_in_eval": spec.ignore_normal_index_in_eval,
                    "has_local_data": self.has_local_data(fid),
                    "has_benchmark": self._benchmark_path_for(fid).exists(),
                }
            )
        return out

    def canonical_scenarios(self, wind_farm: str = "A") -> list[dict[str, Any]]:
        """Retorna o Mapa de Saúde das Turbinas do parque solicitado."""
        fid = wind_farm.strip().upper()
        if fid not in self.registry.wind_farms or not self.has_local_data(fid):
            return []

        catalog = {ev.event_id: ev for ev in load_event_catalog(wind_farm=fid, registry=self.registry)}
        bench_lookup = self._benchmark_events.get(fid, {})

        if fid == "A":
            order = [
                "GEARBOX",
                "GENERATOR_BEARING",
                "HYDRAULIC_GROUP",
                "TRANSFORMER",
                "CONVERTER_COOLING",
                "NORMAL",
            ]
            items: list[dict[str, Any]] = []
            for sub_key in order:
                spec = self.registry.subsystems.get(sub_key)
                if spec is None or not spec.enabled or spec.demo_sample_event_id is None:
                    continue
                eid = int(spec.demo_sample_event_id)
                ev_meta = catalog.get(eid)
                asset_id = ev_meta.asset_id if ev_meta is not None else 0
                bench_ev = bench_lookup.get(eid, {})
                max_crit = int(bench_ev.get("max_criticality", 0))
                raw_lead = bench_ev.get("lead_time_days")
                lead_days = (
                    round(float(raw_lead), 2)
                    if raw_lead is not None and np.isfinite(float(raw_lead))
                    else None
                )
                if spec.key == "NORMAL":
                    fleet_status = "NORMAL"
                elif max_crit >= 72:
                    fleet_status = "CONFIRMED_ALARM"
                else:
                    fleet_status = "SUB_THRESHOLD"

                decision, rationale = _SCADA_DECISION_BY_SUBSYSTEM.get(
                    spec.key, ("Monitorar telemetria SCADA", "")
                )
                items.append(
                    {
                        "event_id": eid,
                        "asset_id": asset_id,
                        "turbine_code": f"{fid}-WTG-{asset_id:02d}",
                        "subsystem_key": spec.key,
                        "subsystem_name_pt": spec.name_pt,
                        "rds_pp_code": spec.rds_pp_code,
                        "default_severity": spec.default_severity,
                        "event_label": "normal" if spec.key == "NORMAL" else "anomaly",
                        "fleet_status": fleet_status,
                        "benchmark_max_criticality": max_crit,
                        "lead_time_days": lead_days,
                        "scada_decision": decision,
                        "decision_rationale": rationale,
                        "avoided_replacement_eur": float(spec.om_benchmark_eur.get("major_replacement", 0.0)),
                        "fmea_file": spec.fmea_file,
                    }
                )
            return items

        # Parques offshore (WF-B 9 turbinas / WF-C 22 turbinas): 1 card por turbina física real,
        # escolhendo o evento de maior criticidade operacional de cada turbina.
        if not bench_lookup and self._benchmark_path_for(fid).exists():
            bench_lookup = self._load_benchmark_lookup(fid)
            self._benchmark_events[fid] = bench_lookup

        by_asset: dict[int, list[Any]] = {}
        for ev in catalog.values():
            by_asset.setdefault(ev.asset_id, []).append(ev)

        items_ext: list[dict[str, Any]] = []
        for asset_id, ev_list in by_asset.items():
            # Prioriza anomalia com maior max_criticality; se só houver normais, pega o normal com menor FP
            ev_list.sort(
                key=lambda e: (
                    0 if e.event_label == "anomaly" else 1,
                    -int(bench_lookup.get(e.event_id, {}).get("max_criticality", 0))
                    if e.event_label == "anomaly"
                    else int(bench_lookup.get(e.event_id, {}).get("max_criticality", 0)),
                    e.event_id,
                )
            )
            ev = ev_list[0]
            bench_ev = bench_lookup.get(ev.event_id, {})
            max_crit = int(bench_ev.get("max_criticality", 0))
            raw_lead = bench_ev.get("lead_time_days")
            lead_days = (
                round(float(raw_lead), 2)
                if raw_lead is not None and np.isfinite(float(raw_lead))
                else None
            )
            fleet_status = (
                "NORMAL"
                if ev.event_label == "normal"
                else ("CONFIRMED_ALARM" if max_crit >= 72 else "SUB_THRESHOLD")
            )
            sub_spec = self.registry.subsystems.get(ev.subsystem_key)
            rds_code = sub_spec.rds_pp_code if sub_spec is not None else "WT-00"
            avoided_eur = (
                float(sub_spec.om_benchmark_eur.get("major_replacement", 0.0))
                if sub_spec is not None
                else 0.0
            )
            decision, rationale = _SCADA_DECISION_BY_SUBSYSTEM.get(
                ev.subsystem_key,
                (
                    "Inspeção Offshore Prioritária (SCADA Avg-only)",
                    "Evento real do parque offshore CARE to Compare v6.",
                ),
            )
            items_ext.append(
                {
                    "event_id": ev.event_id,
                    "asset_id": asset_id,
                    "turbine_code": f"{fid}-WTG-{asset_id:02d}",
                    "subsystem_key": ev.subsystem_key,
                    "subsystem_name_pt": (
                        ev.event_description
                        or (sub_spec.name_pt if sub_spec is not None else "Operação Normal Saudável")
                    ),
                    "rds_pp_code": rds_code,
                    "default_severity": (
                        sub_spec.default_severity
                        if sub_spec is not None
                        else ("HIGH" if ev.event_label == "anomaly" else "NORMAL")
                    ),
                    "event_label": ev.event_label,
                    "fleet_status": fleet_status,
                    "benchmark_max_criticality": max_crit,
                    "lead_time_days": lead_days,
                    "scada_decision": decision,
                    "decision_rationale": rationale,
                    "avoided_replacement_eur": avoided_eur,
                    "fmea_file": sub_spec.fmea_file if sub_spec is not None else None,
                }
            )

        status_rank = {"CONFIRMED_ALARM": 0, "SUB_THRESHOLD": 1, "NORMAL": 2}
        items_ext.sort(
            key=lambda x: (
                status_rank.get(x["fleet_status"], 3),
                -int(x["benchmark_max_criticality"]),
                int(x["asset_id"]),
            )
        )
        return items_ext

    def get_scenario_timeline(self, event_id: int, wind_farm: str = "A") -> dict[str, Any]:
        fid = wind_farm.strip().upper()
        cache_key = (fid, event_id)
        if cache_key in self._timeline_cache:
            return self._timeline_cache[cache_key]

        if fid not in self.registry.wind_farms or not self.has_local_data(fid):
            raise HTTPException(
                status_code=404,
                detail=f"Dados locais do Wind Farm {fid} não encontrados. Execute scripts/download_care_v6.py --all-farms.",
            )

        try:
            # Usa dados reais de ~1 ano quando data/raw existir; fallback automático para samples em CI
            split = load_event_chronological_split(
                event_id=event_id,
                wind_farm=fid,
                registry=self.registry,
                prefer_samples=False,
                fit_ratio=0.80,
                max_fit_rows=18000,
                max_calibration_rows=6000,
            )
        except (KeyError, FileNotFoundError) as exc:
            raise HTTPException(
                status_code=404,
                detail=f"Cenário event_id={event_id} não encontrado no Wind Farm {fid}.",
            ) from exc

        prep = ScadaPreprocessor(split.farm_spec, split.sensor_columns).fit(split.fit_df)
        x_fit = prep.transform(split.fit_df).to_numpy(dtype=float)
        x_cal = prep.transform(split.calibration_df).to_numpy(dtype=float)
        x_pred = prep.transform(split.prediction_df).to_numpy(dtype=float)

        # Mesma configuração auditada do benchmark M2 (run_wfa_benchmark.py)
        ae = AutoencoderNBM(
            alpha=0.03,
            score_metric="rmse",
            max_epochs=30,
            random_state=42,
        ).fit(x_fit, x_cal)

        x_hat_pred = ae.reconstruct(x_pred)
        scores = np.sqrt(np.mean((x_hat_pred - x_pred) ** 2, axis=1))
        flags = scores > ae.threshold_

        pred_df = split.prediction_df.reset_index(drop=True)
        pred_idx = pd.Index(pred_df["time_stamp"])
        gate = ISA182AlarmGate.from_registry(self.registry)
        gate_df = gate.evaluate_series(
            pd.Series(flags, index=pred_idx),
            normal_idx=pd.Series(split.prediction_normal_mask.to_numpy(dtype=bool), index=pred_idx),
        )
        quality = audit_scada_quality(pred_df, split.sensor_columns)

        # Localiza o instante de confirmação precoce (Criticality >= 72 até event_end)
        up_to_end = pred_df["time_stamp"] <= split.meta.event_end
        crit_arr = gate_df["criticality"].to_numpy(dtype=int)
        confirmed_before_end = np.where(up_to_end.to_numpy() & (crit_arr >= gate.confirmed_alarm_criticality))[0]
        all_confirmed = np.where(crit_arr >= gate.confirmed_alarm_criticality)[0]

        in_event = (pred_df["time_stamp"] >= split.meta.event_start) & (
            pred_df["time_stamp"] <= split.meta.event_end
        )
        event_pos = np.where(in_event.to_numpy())[0]
        if len(event_pos) == 0:
            event_pos = np.arange(len(pred_df))
        peak_in_event_pos = int(event_pos[int(np.argmax(scores[event_pos]))])

        first_confirm_pos: int | None = None
        if split.meta.event_label == "anomaly" and len(confirmed_before_end) > 0:
            first_confirm_pos = int(confirmed_before_end[0])
        elif split.meta.event_label == "anomaly" and len(all_confirmed) > 0:
            first_confirm_pos = int(all_confirmed[0])

        # Janela física para ARCANA:
        # - Se houver >= 24 anomalias em geração ativa, usa as primeiras 144 (24 h de degradação sustentada
        #   em produção, evitando parada posterior como no Evento #0 ou B-WTG-06).
        # - Caso contrário (falhas agudas/térmicas de fim de janela como Gearbox #10 e Trafo #68),
        #   usa as últimas 24 leituras da janela do evento antes do término.
        fd_all = split.feature_descriptions
        power_candidates = [
            f"{r['sensor_name']}_avg"
            for _, r in fd_all.iterrows()
            if str(r.get("sensor_name", "")).startswith("power_")
            and "available" not in str(r.get("description", "")).lower()
            and "possible" not in str(r.get("description", "")).lower()
            and f"{r['sensor_name']}_avg" in pred_df.columns
        ]
        pitch_candidates = [
            f"{r['sensor_name']}_avg"
            for _, r in fd_all.iterrows()
            if ("pitch angle" in str(r.get("description", "")).lower() or "position rotor blade" in str(r.get("description", "")).lower())
            and f"{r['sensor_name']}_avg" in pred_df.columns
        ]
        if power_candidates:
            p_arr = pred_df[power_candidates[0]].to_numpy(dtype=float)
            p_thr = max(0.05, float(np.nanpercentile(p_arr, 90)) * 0.05) if np.isfinite(p_arr).any() else 0.05
            generating = np.nan_to_num(p_arr, nan=0.0) > p_thr
            if pitch_candidates:
                generating = generating & (np.nan_to_num(pred_df[pitch_candidates[0]].to_numpy(dtype=float), nan=0.0) < 25.0)
        else:
            generating = np.ones(len(pred_df), dtype=bool)
        anom_generating = np.where(in_event.to_numpy() & generating & flags)[0]
        if len(anom_generating) >= 24:
            arcana_indices = anom_generating[:144]
        else:
            arcana_indices = event_pos[-min(24, len(event_pos)) :]

        is_healthy_normal = split.meta.event_label == "normal" and int(crit_arr.max()) < gate.confirmed_alarm_criticality

        if is_healthy_normal:
            attributions = []
            inferred_sub = "NORMAL"
            arcana_comparison: list[dict[str, Any]] = []
        else:
            explainer = ArcanaExplainer(ae, alpha=0.80, num_iter=250)
            attributions, inferred_sub, raw_imp = explainer.explain_window(
                x_scaled=x_pred[arcana_indices],
                preprocessor=prep,
                raw_window_df=pred_df.iloc[arcana_indices],
                feature_descriptions=split.feature_descriptions,
                registry=self.registry,
                top_k=6,
                freeze_exogenous=True,
            )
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

        # Ponto de decisão operacional: instante do disparo (Crit >= 72) ou pico na janela da falha
        decision_pos = (
            first_confirm_pos
            if first_confirm_pos is not None
            else (peak_in_event_pos if not is_healthy_normal else len(pred_df) - 1)
        )
        eval_row = pred_df.iloc[decision_pos]
        eval_gate = gate_df.iloc[decision_pos]

        lead_days: float | None = None
        if split.meta.event_label == "anomaly" and first_confirm_pos is not None:
            delta_s = (split.meta.event_end - pred_df.iloc[first_confirm_pos]["time_stamp"]).total_seconds()
            lead_days = round(max(0.0, delta_s / 86400.0), 2)

        meta_sub = split.meta.subsystem_key
        if is_healthy_normal:
            effective_sub = "NORMAL"
        elif meta_sub in self.registry.subsystems and meta_sub != "NORMAL":
            effective_sub = meta_sub
        elif inferred_sub in self.registry.subsystems and inferred_sub != "NORMAL":
            effective_sub = inferred_sub
        else:
            effective_sub = "CONVERTER_COOLING" if split.meta.event_label == "anomaly" else "NORMAL"
        # Para picos sub-limiar (ex.: Transformador #68), passa max_criticality na janela do evento
        max_crit_before_end = int(crit_arr[up_to_end.to_numpy()].max()) if up_to_end.any() else int(crit_arr.max())
        report_crit = int(eval_gate["criticality"]) if first_confirm_pos is not None else max_crit_before_end
        report_is_anom = bool(flags[decision_pos]) or (not is_healthy_normal and bool(flags[event_pos].any()))

        detection = NbmDetectionResult(
            wind_farm=fid,
            asset_id=split.meta.asset_id,
            event_id=split.meta.event_id,
            timestamp=eval_row["time_stamp"].to_pydatetime(),
            status_type_id=int(eval_row["status_type_id"]),
            anomaly_score=round(float(scores[decision_pos]), 4),
            threshold=round(float(ae.threshold_), 4),
            is_point_anomaly=report_is_anom,
            criticality=report_crit,
            alarm_state=str(eval_gate["alarm_state"]),  # type: ignore[arg-type]
            alarm_just_confirmed=bool(first_confirm_pos is not None),
            inferred_subsystem_key=effective_sub,
            scada_quality=quality,
            top_arcana_sensors=attributions[:5],
        )
        report = self.copilot.diagnose(detection, estimated_earliness_days=lead_days)

        # Curva esperada normal pelo Autoencoder (°C) para o sensor térmico primário do subsistema
        if fid == "A":
            primary_col = _PRIMARY_THERMAL_BY_SUBSYSTEM.get(effective_sub, "sensor_12_avg")
            plot_cols = [
                c
                for c in _PLOT_SENSORS_BY_SUBSYSTEM.get(
                    effective_sub, _PLOT_SENSORS_BY_SUBSYSTEM["NORMAL"]
                )
                if c in pred_df.columns
            ]
        else:
            # Seleção automática de sensores térmicos relevantes via feature_description.csv (WF-B/C)
            fd = split.feature_descriptions
            desc_low = split.meta.event_description.lower()
            temp_rows = fd[fd["unit"].astype(str).str.contains("C", case=False, na=False)]
            kw_by_sub: dict[str, tuple[str, ...]] = {
                "GEARBOX": ("gearbox oil", "gearbox bearing", "planetary bearing"),
                "TRANSFORMER": ("transformer", "transformator"),
                "HYDRAULIC_GROUP": ("hydraulic oil", "motor temperature", "temperature axis", "hub temperature"),
                "CONVERTER_COOLING": ("converter", "cooling water", "electrical cabinet"),
                "GENERATOR_BEARING": (
                    ("rotor bearing",)
                    if ("rotor" in desc_low or "main bearing" in desc_low)
                    else ("generator bearing", "stator winding", "rotor bearing")
                ),
                "NORMAL": ("gearbox oil", "generator bearing", "rotor bearing"),
            }
            kws = kw_by_sub.get(effective_sub, ("bearing",))
            matched: list[str] = []
            for kw in kws:
                for s in temp_rows[
                    temp_rows["description"].astype(str).str.lower().str.contains(kw, na=False)
                ]["sensor_name"]:
                    col = f"{s}_avg"
                    if col in pred_df.columns and col not in matched:
                        matched.append(col)
            amb_cols = [
                f"{s}_avg"
                for s in temp_rows[
                    temp_rows["description"]
                    .astype(str)
                    .str.lower()
                    .isin(("ambient temperature", "outside temperature"))
                ]["sensor_name"]
                if f"{s}_avg" in pred_df.columns
            ]
            fallback_temps = [
                f"{s}_avg"
                for s in temp_rows["sensor_name"]
                if f"{s}_avg" in pred_df.columns
            ]
            chosen = (matched[:2] + [c for c in amb_cols if c not in matched[:2]] + [c for c in fallback_temps if c not in matched[:2] and c not in amb_cols])[:3]
            primary_col = chosen[0] if chosen else prep.feature_names_out_[0]
            plot_cols = chosen or [primary_col]

        expected_primary_series: np.ndarray | None = None
        if (
            primary_col in prep.feature_names_out_
            and prep.means_ is not None
            and prep.stds_ is not None
        ):
            p_idx = prep.feature_names_out_.index(primary_col)
            expected_primary_series = (
                x_hat_pred[:, p_idx] * float(prep.stds_[primary_col]) + float(prep.means_[primary_col])
            )

        n_rows = len(pred_df)
        stride = max(1, n_rows // 300)
        must_keep = {0, n_rows - 1, peak_in_event_pos, decision_pos}
        if first_confirm_pos is not None:
            must_keep.add(first_confirm_pos)
        indices = sorted(set(range(0, n_rows, stride)) | must_keep)

        points: list[dict[str, Any]] = []
        for idx in indices:
            row = pred_df.iloc[idx]
            g = gate_df.iloc[idx]
            ts = row["time_stamp"]
            sensors_payload = {
                col: (round(float(row[col]), 2) if pd.notna(row[col]) else None)
                for col in plot_cols
            }
            exp_temp = (
                round(float(expected_primary_series[idx]), 2)
                if expected_primary_series is not None
                else None
            )
            power_pct = (
                round(max(0.0, float(row["power_30_avg"])) * 100.0, 1)
                if "power_30_avg" in pred_df.columns and pd.notna(row["power_30_avg"])
                else None
            )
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
                    "expected_primary_temp": exp_temp,
                    "power_pct": power_pct,
                    "sensors": sensors_payload,
                }
            )

        sensor_labels = {
            col: split.readable_name_map.get(col, col).replace(" (avg)", "")
            for col in plot_cols
        }
        scada_decision, decision_rationale = _SCADA_DECISION_BY_SUBSYSTEM.get(
            effective_sub, ("Monitorar telemetria SCADA", "")
        )

        decision_point_idx = next(
            (i for i, p in enumerate(points) if p["step"] == decision_pos),
            len(points) - 1,
        )
        pre_fault_point_idx = next(
            (i for i, p in enumerate(points) if p["in_event_window"]),
            max(0, decision_point_idx - 10),
        )

        payload = {
            "meta": {
                "wind_farm": fid,
                "event_id": split.meta.event_id,
                "asset_id": split.meta.asset_id,
                "turbine_code": f"{fid}-WTG-{split.meta.asset_id:02d}",
                "event_label": split.meta.event_label,
                "subsystem_key": split.meta.subsystem_key,
                "inferred_subsystem_key": inferred_sub,
                "event_description": split.meta.event_description,
                "event_start": split.meta.event_start.isoformat(),
                "event_end": split.meta.event_end.isoformat(),
                "total_steps": n_rows,
                "train_rows_used": int(len(split.fit_df) + len(split.calibration_df)),
                "primary_thermal_sensor": primary_col,
                "primary_thermal_label": sensor_labels.get(primary_col, primary_col),
                "max_criticality": max_crit_before_end,
                "lead_time_days": lead_days,
                "first_confirmed_timestamp": (
                    pred_df.iloc[first_confirm_pos]["time_stamp"].isoformat()
                    if first_confirm_pos is not None
                    else None
                ),
                "scada_decision": scada_decision,
                "decision_rationale": decision_rationale,
                "pre_fault_index": pre_fault_point_idx,
                "decision_index": decision_point_idx,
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
        self._timeline_cache[cache_key] = payload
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


@app.get("/api/farms")
def get_farms() -> dict[str, Any]:
    return {"farms": runtime.list_farms(("A", "B", "C"))}


@app.get("/api/benchmark")
def get_benchmark(wind_farm: str = Query(default="A")) -> dict[str, Any]:
    fid = wind_farm.strip().upper()
    path = runtime._benchmark_path_for(fid)
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Arquivo {path.name} ainda não gerado para o Wind Farm {fid}.",
        )
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/scenarios")
def get_scenarios(wind_farm: str = Query(default="A")) -> dict[str, Any]:
    fid = wind_farm.strip().upper()
    has_data = runtime.has_local_data(fid)
    return {
        "wind_farm": fid,
        "has_local_data": has_data,
        "scenarios": runtime.canonical_scenarios(wind_farm=fid),
    }


@app.get("/api/scenarios/{event_id}/timeline")
def get_scenario_timeline(event_id: int, wind_farm: str = Query(default="A")) -> dict[str, Any]:
    return runtime.get_scenario_timeline(event_id, wind_farm=wind_farm)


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
