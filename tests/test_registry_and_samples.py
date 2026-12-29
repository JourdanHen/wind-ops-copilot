"""Testes unitários e de contrato para o marco fundacional M0 do Wind Ops Copilot."""

from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from wind_ops_copilot.registry import DEFAULT_REGISTRY_PATH, load_registry
from wind_ops_copilot.schemas import (
    ArcanaSensorAttribution,
    CareBenchmarkSummary,
    CopilotDiagnosticReport,
    FmeaCitation,
    NbmDetectionResult,
    ScadaQualityStatus,
    WorkOrderDraft,
)

PROJECT_ROOT = DEFAULT_REGISTRY_PATH.parents[1]


def test_registry_loads_and_covers_all_22_wind_farm_a_events() -> None:
    reg = load_registry()
    assert reg.dataset_version == "6.0"
    assert reg.zenodo_record_id == "15846963"
    assert reg.sampling_interval_minutes == 10

    # Valida correção crítica da fórmula oficial do CARE Score (Accuracy peso 2.0)
    weights = reg.care_benchmark["weights"]
    assert weights["accuracy"] == 2.0
    assert weights["coverage"] == 1.0
    assert weights["earliness"] == 1.0
    assert weights["reliability"] == 1.0
    assert reg.care_benchmark["criticality_threshold"] == 72

    # Wind Farm A ativo no MVP; B e C prontos para expansão plug-and-play
    assert list(reg.active_wind_farms.keys()) == ["A"]
    wfa = reg.wind_farms["A"]
    assert wfa.datasets_count == 22
    assert wfa.anomaly_events_count == 12
    assert wfa.normal_events_count == 10
    assert wfa.ignore_normal_index_in_eval is True
    assert "sensor_5" in wfa.angle_sensors

    # Todos os 22 event_ids reais do Wind Farm A devem estar mapeados exatamente 1 vez
    mapped_events: list[int] = []
    for spec in reg.subsystems.values():
        mapped_events.extend(spec.wfa_event_ids)
    assert len(mapped_events) == 22
    assert len(set(mapped_events)) == 22


def test_all_enabled_subsystems_have_existing_fmea_documents() -> None:
    reg = load_registry()
    fmea_dir = PROJECT_ROOT / "knowledge_base" / "fmea"
    for key, spec in reg.active_subsystems.items():
        assert spec.fmea_file is not None, f"Subsistema ativo {key} sem fmea_file"
        fmea_path = fmea_dir / spec.fmea_file
        assert fmea_path.exists(), f"Arquivo FMEA ausente: {fmea_path}"
        text = fmea_path.read_text(encoding="utf-8")
        assert "doc_id:" in text
        assert f"subsystem_key: {key}" in text


def test_sample_slices_and_metadata_exist_for_ci() -> None:
    reg = load_registry()
    samples_dir = PROJECT_ROOT / reg.samples_path
    event_info = pd.read_csv(samples_dir / "event_info.csv", sep=";")
    feat_desc = pd.read_csv(samples_dir / "feature_description.csv", sep=";")

    assert len(event_info) == 22
    assert (event_info["event_label"] == "anomaly").sum() == 12
    assert (event_info["event_label"] == "normal").sum() == 10
    assert len(feat_desc) == 54

    # Verifica os 5 cenários canônicos de demonstração rápida (Normal + 4 subsistemas de falha)
    for key, spec in reg.active_subsystems.items():
        assert spec.demo_sample_event_id is not None
        sample_csv = samples_dir / "datasets" / f"{spec.demo_sample_event_id}.csv"
        assert sample_csv.exists(), f"Sample CSV ausente para {key}: {sample_csv}"
        df = pd.read_csv(sample_csv, sep=";")
        assert df.shape[1] == 86
        assert {"train", "prediction"}.issubset(set(df["train_test"].unique()))


def test_pydantic_v2_contracts_roundtrip() -> None:
    now = datetime(2023, 10, 15, 12, 0, tzinfo=UTC)
    det = NbmDetectionResult(
        wind_farm="A",
        asset_id=21,
        event_id=72,
        timestamp=now,
        status_type_id=0,
        anomaly_score=3.42,
        threshold=1.85,
        is_point_anomaly=True,
        criticality=74,
        alarm_state="CONFIRMED_ALARM",
        alarm_just_confirmed=True,
        inferred_subsystem_key="GEARBOX",
        scada_quality=ScadaQualityStatus(is_telemetry_reliable=True),
        top_arcana_sensors=[
            ArcanaSensorAttribution(
                sensor_name="sensor_11_avg",
                description="Temperature in gearbox bearing on high speed shaft",
                unit="°C",
                arcana_importance=0.61,
                arcana_bias=-9.4,
                observed_value=78.5,
                expected_normal_value=69.1,
            )
        ],
    )
    report = CopilotDiagnosticReport(
        wind_farm=det.wind_farm,
        asset_id=det.asset_id,
        event_id=det.event_id,
        timestamp=now,
        subsystem_key="GEARBOX",
        subsystem_name_pt="Caixa de Engrenagens (Multiplicadora e Mancal HSS)",
        rds_pp_code="MDK10",
        severity="CRITICAL",
        criticality_score=det.criticality,
        estimated_earliness_days=5.2,
        instrumentation_valid=True,
        root_cause_summary="Elevação térmica sustentada no mancal HSS da multiplicadora.",
        supporting_sensors=["sensor_11_avg", "sensor_12_avg"],
        safety_interlocks=["[FMEA-01 §3.1] Aplicar derating preventivo antes de gripamento."],
        work_order=WorkOrderDraft(
            rds_pp_code="MDK10",
            maintenance_category="MAJOR_REPAIR",
            priority_window_hours=48,
            recommended_crew_size=3,
            estimated_repair_hours=22.0,
            estimated_avoided_replacement_eur=230000.0,
            title="Inspeção boroscópica e análise de óleo no mancal HSS da multiplicadora",
            inspection_checklist=["Coletar amostra ISO 4406", "Executar boroscopia HSS"],
        ),
        citations=[
            FmeaCitation(
                doc_id="FMEA-01",
                section="§3.1",
                excerpt="Aplicar derating preventivo (status_type_id = 1, limitação a 50-70%).",
            )
        ],
    )
    bench = CareBenchmarkSummary(
        wind_farm="A",
        evaluated_events=22,
        anomaly_events=12,
        normal_events=10,
        coverage=0.52,
        accuracy=0.91,
        reliability=0.75,
        earliness=0.64,
        care_score=0.746,
    )
    assert report.work_order.estimated_avoided_replacement_eur == 230000.0
    assert bench.care_score > 0.70
