"""Camada 3B — Ferramentas determinísticas do Agente O&M e verificador zero-alucinação."""

from __future__ import annotations

from typing import Any

from wind_ops_copilot.agent.rag import HybridFmeaIndex, RetrievedFmeaChunk
from wind_ops_copilot.registry import WindOpsRegistry
from wind_ops_copilot.schemas import (
    ArcanaSensorAttribution,
    CopilotDiagnosticReport,
    FmeaCitation,
    ScadaQualityStatus,
)

# Cláusulas obrigatórias de trava de segurança por subsistema (auditoria de conformidade)
MANDATORY_SAFETY_CLAUSE: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "GEARBOX": ("FMEA-01", "§3.1", ("derating", "proibido", "230.000")),
    "GENERATOR_BEARING": ("FMEA-02", "§3.1", ("graxa", "loto", "proibido")),
    "HYDRAULIC_GROUP": ("FMEA-03", "§3.1", ("160", "250 bar", "despressurização", "acumuladores")),
    "TRANSFORMER": ("FMEA-04", "§3.1", ("loto", "aterramento", "alta tensão", "proibido")),
    "CONVERTER_COOLING": ("FMEA-05", "§3.1", ("loto", "capacitores", "barramento dc", "proibido")),
}


def inspect_scada_quality(quality: ScadaQualityStatus) -> dict[str, Any]:
    """Tool 1: avalia se a telemetria SCADA é confiável ou se exige triagem `FMEA-00`."""
    return {
        "is_telemetry_reliable": quality.is_telemetry_reliable,
        "missing_ratio": quality.missing_ratio,
        "high_missing_sensors": list(quality.high_missing_sensors),
        "frozen_sensors": list(quality.frozen_sensors),
        "minmaxstd_inconsistent_sensors": list(quality.minmaxstd_inconsistent_sensors),
        "suspected_maintenance_changepoint": quality.suspected_maintenance_changepoint,
        "recommended_fmea_clause": (
            ("FMEA-00", "§2.1")
            if not quality.is_telemetry_reliable
            else (("FMEA-00", "§2.2") if quality.suspected_maintenance_changepoint else None)
        ),
        "notes": quality.notes,
    }


def explain_arcana_root_cause(
    attributions: list[ArcanaSensorAttribution],
    inferred_subsystem_key: str,
    registry: WindOpsRegistry,
) -> dict[str, Any]:
    """Tool 2: consolida evidências físicas dos top sensores ARCANA e metadados RDS-PP."""
    spec = registry.subsystems.get(inferred_subsystem_key) or registry.subsystems["NORMAL"]
    sensor_lines: list[str] = []
    for attr in attributions[:5]:
        parts = [f"{attr.sensor_name} ({attr.description}): ARCANA {attr.arcana_importance * 100:.1f}%"]
        if attr.observed_value is not None:
            unit = f" {attr.unit}" if attr.unit else ""
            parts.append(f"obs={attr.observed_value:.1f}{unit}")
        if attr.expected_normal_value is not None:
            unit = f" {attr.unit}" if attr.unit else ""
            parts.append(f"esperado={attr.expected_normal_value:.1f}{unit}")
        if attr.thermal_delta_vs_ambient is not None:
            parts.append(f"ΔT_amb={attr.thermal_delta_vs_ambient:+.1f} °C")
        if attr.trend_per_day is not None:
            parts.append(f"tendência={attr.trend_per_day:+.2f}/dia")
        sensor_lines.append(" | ".join(parts))

    return {
        "subsystem_key": spec.key,
        "subsystem_name_pt": spec.name_pt,
        "rds_pp_code": spec.rds_pp_code,
        "physical_signature": spec.physical_signature,
        "supporting_sensors": sensor_lines,
        "om_benchmark_eur": dict(spec.om_benchmark_eur),
        "om_repair_hours": dict(spec.om_repair_hours),
    }


def retrieve_fmea_procedure(
    index: HybridFmeaIndex,
    query: str,
    subsystem_key: str | None = None,
    top_k: int = 5,
    include_scada_quality_doc: bool = False,
) -> tuple[list[RetrievedFmeaChunk], list[FmeaCitation]]:
    """Tool 3: recupera cláusulas FMEA via Hybrid RAG (`BM25 + Dense RRF`)."""
    hits = index.search(
        query=query,
        top_k=top_k,
        subsystem_key=subsystem_key,
        include_scada_quality_doc=include_scada_quality_doc,
    )
    citations = [
        FmeaCitation(
            doc_id=hit.chunk.doc_id,
            section=hit.chunk.section,
            excerpt=hit.chunk.excerpt,
        )
        for hit in hits
    ]
    return hits, citations


def verify_report_compliance(
    report: CopilotDiagnosticReport,
    index: HybridFmeaIndex,
) -> tuple[bool, list[str]]:
    """Tool 4: audita zero-alucinação em citações, travas de segurança e integridade do laudo."""
    violations: list[str] = []

    if not report.citations:
        violations.append("Laudo sem nenhuma citação FMEA verificável.")

    cited_pairs: set[tuple[str, str]] = set()
    for cit in report.citations:
        if not index.has_citation(cit.doc_id, cit.section):
            violations.append(f"Citação inexistente na base FMEA: {cit.doc_id} {cit.section}")
        else:
            cited_pairs.add((cit.doc_id, cit.section))

    # Se a instrumentação foi marcada inválida, exigir citação FMEA-00 §2.1
    if not report.instrumentation_valid and ("FMEA-00", "§2.1") not in cited_pairs:
        violations.append("Falha de telemetria SCADA exige citação obrigatória [FMEA-00 §2.1].")

    # Para os 4 subsistemas de falha ativa (exceto triagem FMEA-00 §2.2 de change-point), exigir trava §3.1
    is_changepoint_retrain = ("FMEA-00", "§2.2") in cited_pairs and report.rds_pp_code == "WT-00"
    if report.instrumentation_valid and not is_changepoint_retrain and report.subsystem_key in MANDATORY_SAFETY_CLAUSE:
        req_doc, req_sec, keywords = MANDATORY_SAFETY_CLAUSE[report.subsystem_key]
        if (req_doc, req_sec) not in cited_pairs:
            violations.append(f"Trava de segurança obrigatória ausente nas citações: {req_doc} {req_sec}")
        interlocks_blob = " ".join(report.safety_interlocks).lower()
        if not report.safety_interlocks or not any(kw in interlocks_blob for kw in keywords):
            violations.append(
                f"safety_interlocks não contém a trava física obrigatória de {req_doc} {req_sec}."
            )

    if not report.work_order.inspection_checklist:
        violations.append("WorkOrderDraft sem checklist de inspeção de campo.")

    return len(violations) == 0, violations
