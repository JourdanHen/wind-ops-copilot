"""Camada 3C — Copiloto de O&M Eólico (Single Agent + Tool Calling + Fallback Offline).

Orquestra as 4 ferramentas (`inspect_scada_quality`, `explain_arcana_root_cause`,
`retrieve_fmea_procedure` e `verify_report_compliance`) para transformar um evento
`NbmDetectionResult` em um `CopilotDiagnosticReport` + `WorkOrderDraft` auditável,
com suporte opcional a Gemini/OpenAI e fallback determinístico 100% offline.
"""

from __future__ import annotations

import json
import os
import re

from wind_ops_copilot.agent.rag import HybridFmeaIndex
from wind_ops_copilot.agent.tools import (
    MANDATORY_SAFETY_CLAUSE,
    explain_arcana_root_cause,
    inspect_scada_quality,
    retrieve_fmea_procedure,
    verify_report_compliance,
)
from wind_ops_copilot.registry import WindOpsRegistry, load_registry
from wind_ops_copilot.schemas import (
    CopilotDiagnosticReport,
    FmeaCitation,
    NbmDetectionResult,
    SeverityLevel,
    WorkOrderDraft,
)

# Equipe recomendada (Carroll et al., 2016 — Minor/Major Repair planejado)
_RECOMMENDED_CREW: dict[str, int] = {
    "NORMAL": 1,
    "GEARBOX": 3,
    "GENERATOR_BEARING": 3,
    "HYDRAULIC_GROUP": 2,
    "TRANSFORMER": 3,
    "CONVERTER_COOLING": 2,
}


class WindOpsCopilot:
    """Agente de Diagnóstico O&M ancorado em ARCANA + Hybrid RAG FMEA + Carroll (2016)."""

    def __init__(
        self,
        registry: WindOpsRegistry | None = None,
        fmea_index: HybridFmeaIndex | None = None,
        use_llm: bool = False,
        llm_provider: str = "gemini",
        model_name: str | None = None,
    ) -> None:
        self.registry = registry or load_registry()
        self.fmea_index = fmea_index or HybridFmeaIndex()
        self.use_llm = bool(use_llm)
        self.llm_provider = llm_provider.lower()
        self.model_name = model_name

    def _build_deterministic_report(
        self,
        detection: NbmDetectionResult,
        estimated_earliness_days: float | None = None,
    ) -> CopilotDiagnosticReport:
        quality_info = inspect_scada_quality(detection.scada_quality)
        sub_key = detection.inferred_subsystem_key
        if sub_key not in self.registry.subsystems:
            sub_key = "NORMAL"

        # 1) Triagem de qualidade SCADA / change-point pós-manutenção (FMEA-00)
        if not detection.scada_quality.is_telemetry_reliable:
            return self._build_scada_quality_report(detection, quality_info, estimated_earliness_days)

        if detection.scada_quality.suspected_maintenance_changepoint and detection.alarm_state != "NORMAL":
            return self._build_changepoint_report(detection, quality_info, estimated_earliness_days)

        spec = self.registry.subsystems[sub_key]
        arcana_info = explain_arcana_root_cause(detection.top_arcana_sensors, sub_key, self.registry)

        # Detecta caso de pico pontual sub-limiar em falha real (ex.: Transformador #68 com Crit < 36)
        is_subthreshold_fault_spike = (
            sub_key != "NORMAL"
            and detection.alarm_state == "NORMAL"
            and detection.is_point_anomaly
            and detection.criticality > 0
        )

        # 2) Operação normal saudável
        if (sub_key == "NORMAL" or detection.alarm_state == "NORMAL") and not is_subthreshold_fault_spike:
            _, norm_cits = retrieve_fmea_procedure(
                self.fmea_index,
                query="operação saudável regimes SCADA status_type_id normal",
                subsystem_key="NORMAL",
                top_k=2,
            )
            return CopilotDiagnosticReport(
                wind_farm=detection.wind_farm,
                asset_id=detection.asset_id,
                event_id=detection.event_id,
                timestamp=detection.timestamp,
                subsystem_key="NORMAL",
                subsystem_name_pt=self.registry.subsystems["NORMAL"].name_pt,
                rds_pp_code=self.registry.subsystems["NORMAL"].rds_pp_code,
                severity="NORMAL",
                criticality_score=detection.criticality,
                estimated_earliness_days=estimated_earliness_days,
                instrumentation_valid=True,
                root_cause_summary=(
                    f"Turbina {detection.asset_id} (WF-{detection.wind_farm}) em regime nominal saudável "
                    f"(score={detection.anomaly_score:.3f} vs. limiar={detection.threshold:.3f}, "
                    f"Criticality={detection.criticality}). Nenhuma intervenção corretiva necessária."
                ),
                supporting_sensors=arcana_info["supporting_sensors"] or ["Sensores SCADA dentro da faixa normal"],
                safety_interlocks=["Manter monitoramento contínuo NBM (10 min); nenhuma trava ativa."],
                work_order=WorkOrderDraft(
                    rds_pp_code="WT-00",
                    maintenance_category="INSPECTION",
                    priority_window_hours=168,
                    recommended_crew_size=1,
                    estimated_repair_hours=0.0,
                    estimated_avoided_replacement_eur=0.0,
                    title=f"Monitoramento de Rotina — Turbina {detection.asset_id} (Sem Anomalia)",
                    inspection_checklist=[
                        "Confirmar estabilidade do escore NBM e Criticality < 36 na próxima janela diária."
                    ],
                ),
                citations=norm_cits,
            )

        # 3) Falha confirmada ou pré-alerta em subsistema físico (FMEA-01..04)
        top_tags = " ".join(a.sensor_name for a in detection.top_arcana_sensors[:3])
        query = f"{spec.name_pt} {spec.rds_pp_code} {top_tags} trava segurança inspeção manutenção"
        _, rag_citations = retrieve_fmea_procedure(
            self.fmea_index,
            query=query,
            subsystem_key=sub_key,
            top_k=5,
        )

        # Garante inclusão explícita da trava §3.1 + ações §3.2..§3.4 do documento FMEA oficial
        citations = self._ensure_action_clauses(sub_key, rag_citations)

        safety_interlocks: list[str] = []
        checklist: list[str] = []
        for cit in citations:
            if cit.section == "§3.1":
                safety_interlocks.append(f"[{cit.doc_id} {cit.section}] {cit.excerpt}")
            elif cit.section.startswith("§3."):
                checklist.append(f"[{cit.doc_id} {cit.section}] {cit.excerpt}")

        if not checklist:
            checklist = [f"[{cit.doc_id} {cit.section}] {cit.excerpt}" for cit in citations[:3]]

        severity: SeverityLevel = (
            spec.default_severity  # type: ignore[assignment]
            if detection.alarm_state == "CONFIRMED_ALARM"
            else "MEDIUM"
        )
        priority_hours = 24 if severity == "CRITICAL" else (48 if severity == "HIGH" else 72)
        maint_cat = "MAJOR_REPAIR" if detection.alarm_state == "CONFIRMED_ALARM" else "INSPECTION"
        repair_hours = float(
            spec.om_repair_hours.get(
                "major_repair" if maint_cat == "MAJOR_REPAIR" else "minor_repair",
                12.0,
            )
        )
        avoided_eur = float(spec.om_benchmark_eur.get("major_replacement", 0.0))

        # Prioriza exibir o sensor primário do subsistema se estiver entre os top drivers ARCANA
        primary_set = set(spec.primary_sensors)
        matched_line = next(
            (
                line
                for attr, line in zip(
                    detection.top_arcana_sensors[:5], arcana_info["supporting_sensors"], strict=False
                )
                if attr.sensor_name in primary_set
            ),
            None,
        )
        top_sensor_str = (
            matched_line
            or (arcana_info["supporting_sensors"][0] if arcana_info["supporting_sensors"] else "")
            or ", ".join(spec.primary_sensors[:2])
        )

        if is_subthreshold_fault_spike:
            root_summary = (
                f"[PICO SUB-LIMIAR · Criticality={detection.criticality} < 72] "
                f"O Autoencoder NBM detectou desvios pontuais acima do limiar conformal "
                f"(score={detection.anomaly_score:.2f} > {detection.threshold:.2f}) na Turbina "
                f"{detection.asset_id} (WF-{detection.wind_farm}), associáveis a {spec.name_pt} "
                f"(RDS-PP {spec.rds_pp_code}), porém sem sustentação contínua de 12 h para disparo "
                f"automático ISA-18.2 (limitação típica de falhas elétricas rápidas em SCADA 10-min; "
                f"Nogueira et al., 2026). Driver interno: {top_sensor_str}."
            )
        else:
            lead_txt = (
                f" · Antecedência={estimated_earliness_days:.1f} dias antes da parada"
                if estimated_earliness_days is not None and estimated_earliness_days > 0
                else ""
            )
            phys_sig = (
                spec.physical_signature
                if detection.wind_farm == "A"
                else re.sub(r"\s*\(sensor_\d+_[a-z]+\)", "", spec.physical_signature)
            )
            root_summary = (
                f"[{detection.alarm_state} · Criticality={detection.criticality}{lead_txt}] "
                f"Degradação sustentada em {spec.name_pt} (RDS-PP {spec.rds_pp_code}) na Turbina "
                f"{detection.asset_id} (WF-{detection.wind_farm}). "
                f"Evidência ARCANA: {top_sensor_str}. {phys_sig}"
            )

        return CopilotDiagnosticReport(
            wind_farm=detection.wind_farm,
            asset_id=detection.asset_id,
            event_id=detection.event_id,
            timestamp=detection.timestamp,
            subsystem_key=spec.key,
            subsystem_name_pt=spec.name_pt,
            rds_pp_code=spec.rds_pp_code,
            severity=severity,
            criticality_score=detection.criticality,
            estimated_earliness_days=estimated_earliness_days,
            instrumentation_valid=True,
            root_cause_summary=root_summary,
            supporting_sensors=arcana_info["supporting_sensors"],
            safety_interlocks=safety_interlocks,
            work_order=WorkOrderDraft(
                rds_pp_code=spec.rds_pp_code,
                maintenance_category=maint_cat,
                priority_window_hours=priority_hours,
                recommended_crew_size=_RECOMMENDED_CREW.get(sub_key, 2),
                estimated_repair_hours=repair_hours,
                estimated_avoided_replacement_eur=avoided_eur,
                title=f"OS Preventiva [{spec.rds_pp_code}] — {spec.name_pt} (Turbina {detection.asset_id})",
                inspection_checklist=checklist,
            ),
            citations=citations,
        )

    def _ensure_action_clauses(
        self,
        subsystem_key: str,
        initial: list[FmeaCitation],
    ) -> list[FmeaCitation]:
        """Garante que a trava `§3.1` e as ações `§3.2..§3.4` do subsistema constem sem duplicatas."""
        ordered: list[FmeaCitation] = []
        seen: set[tuple[str, str]] = set()

        if subsystem_key in MANDATORY_SAFETY_CLAUSE:
            doc_id = MANDATORY_SAFETY_CLAUSE[subsystem_key][0]
            for sec in ("§3.1", "§3.2", "§3.3", "§3.4"):
                chunk = self.fmea_index.get_chunk(doc_id, sec)
                if chunk is not None:
                    ordered.append(
                        FmeaCitation(doc_id=chunk.doc_id, section=chunk.section, excerpt=chunk.excerpt)
                    )
                    seen.add((chunk.doc_id, chunk.section))

        for cit in initial:
            key = (cit.doc_id, cit.section)
            if key not in seen:
                ordered.append(cit)
                seen.add(key)

        return ordered[:6]

    def _build_scada_quality_report(
        self,
        detection: NbmDetectionResult,
        quality_info: dict,
        estimated_earliness_days: float | None,
    ) -> CopilotDiagnosticReport:
        chunk_21 = self.fmea_index.get_chunk("FMEA-00", "§2.1")
        citations = (
            [FmeaCitation(doc_id=chunk_21.doc_id, section=chunk_21.section, excerpt=chunk_21.excerpt)]
            if chunk_21 is not None
            else []
        )
        return CopilotDiagnosticReport(
            wind_farm=detection.wind_farm,
            asset_id=detection.asset_id,
            event_id=detection.event_id,
            timestamp=detection.timestamp,
            subsystem_key="NORMAL",
            subsystem_name_pt="Anomalia de Instrumentação / Aquisição SCADA",
            rds_pp_code="WT-00",
            severity="LOW",
            criticality_score=detection.criticality,
            estimated_earliness_days=estimated_earliness_days,
            instrumentation_valid=False,
            root_cause_summary=(
                f"Telemetria SCADA comprometida na Turbina {detection.asset_id} "
                f"(missing={quality_info['missing_ratio'] * 100:.1f}%; {quality_info['notes']}). "
                "Conforme [FMEA-00 §2.1], não mobilizar equipe mecânica antes de auditar PLC/gateway."
            ),
            supporting_sensors=quality_info["high_missing_sensors"]
            or quality_info["frozen_sensors"]
            or ["Canais SCADA degradados"],
            safety_interlocks=[
                "[FMEA-00 §2.1] Não emitir OS corretiva mecânica com base em telemetria corrompida."
            ],
            work_order=WorkOrderDraft(
                rds_pp_code="WT-00",
                maintenance_category="INSPECTION",
                priority_window_hours=48,
                recommended_crew_size=1,
                estimated_repair_hours=2.0,
                estimated_avoided_replacement_eur=0.0,
                title=f"Auditoria Remota SCADA / PLC — Turbina {detection.asset_id}",
                inspection_checklist=[
                    "[FMEA-00 §2.1] Inspecionar remotamente comunicação PLC/gateway e sensores congelados/NaN.",
                    "[FMEA-00 §2.3] Cruzar temperatura ambiente e velocidade do vento com turbinas vizinhas.",
                ],
            ),
            citations=citations,
        )

    def _build_changepoint_report(
        self,
        detection: NbmDetectionResult,
        quality_info: dict,
        estimated_earliness_days: float | None,
    ) -> CopilotDiagnosticReport:
        chunk_22 = self.fmea_index.get_chunk("FMEA-00", "§2.2")
        citations = (
            [FmeaCitation(doc_id=chunk_22.doc_id, section=chunk_22.section, excerpt=chunk_22.excerpt)]
            if chunk_22 is not None
            else []
        )
        return CopilotDiagnosticReport(
            wind_farm=detection.wind_farm,
            asset_id=detection.asset_id,
            event_id=detection.event_id,
            timestamp=detection.timestamp,
            subsystem_key=detection.inferred_subsystem_key,
            subsystem_name_pt="Change-Point Pós-Manutenção (Recalibração NBM)",
            rds_pp_code="WT-00",
            severity="LOW",
            criticality_score=detection.criticality,
            estimated_earliness_days=estimated_earliness_days,
            instrumentation_valid=True,
            root_cause_summary=(
                f"Degrau estacionário após retorno de manutenção detectado na Turbina {detection.asset_id}. "
                "Conforme [FMEA-00 §2.2] (Letzgus, 2020; Roelofs et al., 2021), aprovar novo patamar "
                "e agendar recalibração/retreino do Autoencoder NBM em vez de intervenção de campo."
            ),
            supporting_sensors=[a.sensor_name for a in detection.top_arcana_sensors[:3]]
            or [quality_info["notes"] or "Degrau pós-manutenção"],
            safety_interlocks=[
                "[FMEA-00 §2.2] Confirmar ausência de tendência térmica ascendente (ΔT/Δt ≈ 0) antes do retreino."
            ],
            work_order=WorkOrderDraft(
                rds_pp_code="WT-00",
                maintenance_category="INSPECTION",
                priority_window_hours=72,
                recommended_crew_size=1,
                estimated_repair_hours=1.0,
                estimated_avoided_replacement_eur=0.0,
                title=f"Recalibração NBM Pós-Manutenção — Turbina {detection.asset_id}",
                inspection_checklist=[
                    "[FMEA-00 §2.2] Validar logbook de O&M (troca de óleo/retrofit) e retreinar NBM."
                ],
            ),
            citations=citations,
        )

    def _try_llm_refinement(
        self,
        base_report: CopilotDiagnosticReport,
        detection: NbmDetectionResult,
    ) -> CopilotDiagnosticReport | None:
        """Tenta enriquecer a narrativa via Gemini/OpenAI mantendo validação Pydantic + citações."""
        prompt = (
            "Você é um Engenheiro Sênior de Confiabilidade Eólica (O&M). "
            "Com base exclusivamente no JSON determinístico e nas citações FMEA abaixo, "
            "retorne um JSON estritamente válido no mesmo schema `CopilotDiagnosticReport`, "
            "sem inventar citações, valores ou códigos RDS-PP.\n\n"
            f"DETECÇÃO:\n{detection.model_dump_json(indent=2)}\n\n"
            f"LAUDO BASE VERIFICADO:\n{base_report.model_dump_json(indent=2)}"
        )
        try:
            if self.llm_provider == "gemini" and os.getenv("GEMINI_API_KEY"):
                from google import genai  # type: ignore[import-not-found]

                client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
                resp = client.models.generate_content(
                    model=self.model_name or "gemini-2.5-flash",
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": CopilotDiagnosticReport,
                    },
                )
                return CopilotDiagnosticReport.model_validate_json(resp.text)

            if self.llm_provider == "openai" and os.getenv("OPENAI_API_KEY"):
                from openai import OpenAI  # type: ignore[import-not-found]

                client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                resp = client.chat.completions.create(
                    model=self.model_name or "gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                )
                content = resp.choices[0].message.content or ""
                return CopilotDiagnosticReport.model_validate(json.loads(content))
        except (ImportError, OSError, RuntimeError, ValueError, TypeError):
            return None
        return None

    def diagnose(
        self,
        detection: NbmDetectionResult,
        estimated_earliness_days: float | None = None,
    ) -> CopilotDiagnosticReport:
        """Gera e audita `CopilotDiagnosticReport` com garantia de 100% de conformidade FMEA."""
        report = self._build_deterministic_report(detection, estimated_earliness_days)

        if self.use_llm:
            candidate = self._try_llm_refinement(report, detection)
            if candidate is not None:
                ok, _ = verify_report_compliance(candidate, self.fmea_index)
                if ok:
                    return candidate

        ok, violations = verify_report_compliance(report, self.fmea_index)
        if not ok:
            raise RuntimeError(f"Falha de conformidade no laudo determinístico: {violations}")
        return report
