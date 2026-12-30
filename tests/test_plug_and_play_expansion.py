"""Teste automatizado de expansão plug-and-play (M6): novo subsistema + Wind Farm B sem alterar código."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml

from wind_ops_copilot.agent import HybridFmeaIndex, WindOpsCopilot, verify_report_compliance
from wind_ops_copilot.detection import ArcanaExplainer
from wind_ops_copilot.registry import DEFAULT_REGISTRY_PATH, load_registry
from wind_ops_copilot.schemas import (
    ArcanaSensorAttribution,
    NbmDetectionResult,
    ScadaQualityStatus,
)


def test_plug_and_play_enabling_converter_cooling_and_wind_farm_b(tmp_path: Path) -> None:
    """Ativar CONVERTER_COOLING + FMEA-05 e Wind Farm B via config funciona com zero mudança de código."""
    # 1) Copia registry e ativa CONVERTER_COOLING e Wind Farm B
    raw_cfg = yaml.safe_load(DEFAULT_REGISTRY_PATH.read_text(encoding="utf-8"))
    raw_cfg["wind_farms"]["B"]["enabled"] = True
    raw_cfg["subsystems"]["CONVERTER_COOLING"]["enabled"] = True
    raw_cfg["subsystems"]["CONVERTER_COOLING"]["fmea_file"] = "FMEA-05-Conversor-VCS.md"

    custom_reg_path = tmp_path / "wind_farms_registry.yaml"
    custom_reg_path.write_text(yaml.safe_dump(raw_cfg, sort_keys=False), encoding="utf-8")

    # 2) Copia FMEAs existentes + adiciona novo FMEA-05 em pasta temporária
    fmea_dir = tmp_path / "fmea"
    fmea_dir.mkdir()
    src_fmea_dir = DEFAULT_REGISTRY_PATH.parents[1] / "knowledge_base" / "fmea"
    for md in src_fmea_dir.glob("FMEA-*.md"):
        (fmea_dir / md.name).write_text(md.read_text(encoding="utf-8"), encoding="utf-8")

    (fmea_dir / "FMEA-05-Conversor-VCS.md").write_text(
        """---
doc_id: FMEA-05
subsystem_key: CONVERTER_COOLING
rds_pp_code: MKY10
domain: Power Electronics & VCS Cooling
primary_tags: [sensor_10_avg, sensor_8_avg, sensor_9_avg]
version: "1.0"
---

# FMEA-05 — Conversor de Potência e Arrefecimento VCS (`MKY10`)

## 3. Travas de Segurança e Plano de Ação de O&M
- **3.1 [FMEA-05 §3.1]** **TRAVA DE SEGURANÇA:** Desenergizar o barramento DC (LOTO) e aguardar descarga completa dos capacitores antes de abrir o gabinete do conversor IGBT.
- **3.2 [FMEA-05 §3.2]** Inspecionar bomba de circulação VCS, nível de glicol e condutividade da água de arrefecimento (`sensor_10_avg`).
""",
        encoding="utf-8",
    )

    # 3) Valida ativação sem tocar em nenhum código-fonte
    reg = load_registry(custom_reg_path)
    assert "B" in reg.active_wind_farms
    assert reg.wind_farms["B"].prefer_avg_statistics_only is True
    assert "CONVERTER_COOLING" in reg.active_subsystems

    # ARCANA infere CONVERTER_COOLING a partir de sensor_10_avg
    inferred = ArcanaExplainer.infer_subsystem({"sensor_10_avg": 0.65, "sensor_8_avg": 0.20}, reg)
    assert inferred == "CONVERTER_COOLING"

    # Hybrid RAG indexa FMEA-05 e Copiloto emite OS completa para MKY10
    index = HybridFmeaIndex(fmea_dir=fmea_dir)
    assert index.has_citation("FMEA-05", "§3.1")

    copilot = WindOpsCopilot(registry=reg, fmea_index=index, use_llm=False)
    det = NbmDetectionResult(
        wind_farm="B",
        asset_id=7,
        event_id=999,
        timestamp=datetime(2024, 1, 15, 10, 0, 0),
        status_type_id=0,
        anomaly_score=3.8,
        threshold=1.5,
        is_point_anomaly=True,
        criticality=80,
        alarm_state="CONFIRMED_ALARM",
        alarm_just_confirmed=True,
        inferred_subsystem_key=inferred,
        scada_quality=ScadaQualityStatus(),
        top_arcana_sensors=[
            ArcanaSensorAttribution(
                sensor_name="sensor_10_avg",
                description="VCS cooling water temperature",
                unit="°C",
                arcana_importance=0.65,
                arcana_bias=-3.1,
            )
        ],
    )
    report = copilot.diagnose(det)
    ok, violations = verify_report_compliance(report, index)
    assert ok, violations
    assert report.subsystem_key == "CONVERTER_COOLING"
    assert report.rds_pp_code == "MKY10"
    assert report.work_order.estimated_avoided_replacement_eur == 13000.0
    assert any(c.doc_id == "FMEA-05" for c in report.citations)
