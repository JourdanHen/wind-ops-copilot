"""Testes do Marco M4: Hybrid RAG (`BM25 + Dense RRF`) e Copiloto O&M Zero-Alucinação."""

from __future__ import annotations

import json
from pathlib import Path

from wind_ops_copilot.agent import (
    HybridFmeaIndex,
    WindOpsCopilot,
    verify_report_compliance,
)
from wind_ops_copilot.schemas import (
    ArcanaSensorAttribution,
    FmeaCitation,
    NbmDetectionResult,
    ScadaQualityStatus,
)

GOLDEN_PATH = Path(__file__).resolve().parents[1] / "evals" / "golden_scenarios.json"


def test_hybrid_fmea_index_indexes_all_five_fmeas_and_retrieves_exact_clauses() -> None:
    index = HybridFmeaIndex()
    docs = {d["doc_id"] for d in index.list_documents()}
    assert {"FMEA-00", "FMEA-01", "FMEA-02", "FMEA-03", "FMEA-04", "FMEA-05"}.issubset(docs)

    # Verifica existência das travas críticas §3.1 + triagens FMEA-00 §2.1/§2.2
    for doc_id, sec in (
        ("FMEA-00", "§2.1"),
        ("FMEA-00", "§2.2"),
        ("FMEA-01", "§3.1"),
        ("FMEA-02", "§3.1"),
        ("FMEA-03", "§3.1"),
        ("FMEA-04", "§3.1"),
        ("FMEA-05", "§3.1"),
    ):
        assert index.has_citation(doc_id, sec), f"Cláusula ausente: {doc_id} {sec}"

    # Busca híbrida sobre tags SCADA exatos e termos de segurança
    hits_gbx = index.search("sensor_11_avg derating gearbox 230.000", top_k=3)
    assert any(h.chunk.doc_id == "FMEA-01" and h.chunk.section == "§3.1" for h in hits_gbx)

    hits_hyd = index.search("acumuladores nitrogênio 160-250 bar despressurização sensor_41_avg", top_k=3)
    assert hits_hyd[0].chunk.doc_id == "FMEA-03"
    assert hits_hyd[0].chunk.section == "§3.1"

    hits_trafo = index.search("BAA10 aterramento temporário trifásico alta tensão sensor_39_avg", top_k=3)
    assert hits_trafo[0].chunk.doc_id == "FMEA-04"
    assert hits_trafo[0].chunk.section == "§3.1"


def test_copilot_passes_100_percent_of_golden_scenarios_with_mandatory_interlocks() -> None:
    payload = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    scenarios = payload["scenarios"]
    assert len(scenarios) == 7

    copilot = WindOpsCopilot(use_llm=False)

    for sc in scenarios:
        detection = NbmDetectionResult(
            wind_farm=sc["wind_farm"],
            asset_id=sc["asset_id"],
            event_id=sc["event_id"],
            timestamp=sc["timestamp"],
            status_type_id=sc["status_type_id"],
            anomaly_score=sc["anomaly_score"],
            threshold=sc["threshold"],
            is_point_anomaly=sc["is_point_anomaly"],
            criticality=sc["criticality"],
            alarm_state=sc["alarm_state"],
            alarm_just_confirmed=sc["alarm_just_confirmed"],
            inferred_subsystem_key=sc["inferred_subsystem_key"],
            scada_quality=ScadaQualityStatus(**sc["scada_quality"]),
            top_arcana_sensors=[ArcanaSensorAttribution(**a) for a in sc["top_arcana_sensors"]],
        )

        report = copilot.diagnose(detection, estimated_earliness_days=sc["estimated_earliness_days"])
        ok, violations = verify_report_compliance(report, copilot.fmea_index)
        assert ok, f"Cenário {sc['scenario_id']} falhou conformidade: {violations}"

        exp = sc["expected"]
        assert report.subsystem_key == exp["subsystem_key"]
        assert report.rds_pp_code == exp["rds_pp_code"]
        assert report.severity == exp["severity"]
        assert report.instrumentation_valid is exp["instrumentation_valid"]
        assert report.work_order.estimated_avoided_replacement_eur == exp["avoided_replacement_eur"]

        cited_pairs = {(c.doc_id, c.section) for c in report.citations}
        req_doc, req_sec = exp["required_citation"]
        assert (req_doc, req_sec) in cited_pairs, f"{sc['scenario_id']}: falta {req_doc} {req_sec}"

        interlocks_text = " ".join(report.safety_interlocks).lower()
        assert exp["required_interlock_keyword"].lower() in interlocks_text


def test_compliance_verifier_blocks_hallucinated_citation_and_missing_interlock() -> None:
    payload = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    sc = payload["scenarios"][0]  # GEARBOX

    copilot = WindOpsCopilot(use_llm=False)
    detection = NbmDetectionResult(
        wind_farm=sc["wind_farm"],
        asset_id=sc["asset_id"],
        event_id=sc["event_id"],
        timestamp=sc["timestamp"],
        status_type_id=sc["status_type_id"],
        anomaly_score=sc["anomaly_score"],
        threshold=sc["threshold"],
        is_point_anomaly=sc["is_point_anomaly"],
        criticality=sc["criticality"],
        alarm_state=sc["alarm_state"],
        alarm_just_confirmed=sc["alarm_just_confirmed"],
        inferred_subsystem_key=sc["inferred_subsystem_key"],
        scada_quality=ScadaQualityStatus(**sc["scada_quality"]),
        top_arcana_sensors=[ArcanaSensorAttribution(**a) for a in sc["top_arcana_sensors"]],
    )
    report = copilot.diagnose(detection)

    # 1) Injeta citação alucinada -> deve ser rejeitado
    bad_cit = report.model_copy(
        update={
            "citations": [
                *report.citations,
                FmeaCitation(doc_id="FMEA-99", section="§9.9", excerpt="Alucinação"),
            ]
        }
    )
    ok_cit, viol_cit = verify_report_compliance(bad_cit, copilot.fmea_index)
    assert not ok_cit
    assert any("FMEA-99" in v for v in viol_cit)

    # 2) Remove trava §3.1 -> deve ser rejeitado
    no_lock = report.model_copy(
        update={
            "citations": [c for c in report.citations if c.section != "§3.1"],
            "safety_interlocks": ["Nenhuma trava"],
        }
    )
    ok_lock, viol_lock = verify_report_compliance(no_lock, copilot.fmea_index)
    assert not ok_lock
    assert len(viol_lock) >= 2
