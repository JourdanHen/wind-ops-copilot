"""Contratos de dados tipados (Pydantic v2) entre as 4 camadas do Wind Ops Copilot."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SeverityLevel = Literal["NORMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
AlarmState = Literal["NORMAL", "PRE_WARNING", "CONFIRMED_ALARM"]


class ScadaQualityStatus(BaseModel):
    """Diagnóstico determinístico de integridade de sinais SCADA (10 min)."""

    missing_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    high_missing_sensors: list[str] = Field(default_factory=list)
    frozen_sensors: list[str] = Field(default_factory=list)
    minmaxstd_inconsistent_sensors: list[str] = Field(default_factory=list)
    suspected_maintenance_changepoint: bool = False
    is_telemetry_reliable: bool = True
    notes: str = ""


class ArcanaSensorAttribution(BaseModel):
    """Atribuição esparsa de causa raiz por sensor calculada via ARCANA (Roelofs et al., 2021)."""

    sensor_name: str
    description: str
    unit: str = ""
    arcana_importance: float = Field(ge=0.0, le=1.0)
    arcana_bias: float
    observed_value: float | None = None
    expected_normal_value: float | None = None
    thermal_delta_vs_ambient: float | None = None
    trend_per_day: float | None = None


class NbmDetectionResult(BaseModel):
    """Saída matemática da Camada 2 (Autoencoder NBM + Criticality + Gate ISA-18.2 + ARCANA)."""

    wind_farm: str
    asset_id: int
    event_id: int
    timestamp: datetime
    status_type_id: int
    anomaly_score: float = Field(ge=0.0)
    threshold: float = Field(ge=0.0)
    is_point_anomaly: bool
    criticality: int = Field(ge=0)
    alarm_state: AlarmState = "NORMAL"
    alarm_just_confirmed: bool = False
    inferred_subsystem_key: str = "NORMAL"
    scada_quality: ScadaQualityStatus
    top_arcana_sensors: list[ArcanaSensorAttribution] = Field(default_factory=list)


class CareBenchmarkSummary(BaseModel):
    """Métricas oficiais do benchmark CARE to Compare (Gück et al., 2024)."""

    wind_farm: str
    evaluated_events: int
    anomaly_events: int
    normal_events: int
    coverage: float = Field(ge=0.0, le=1.0)
    accuracy: float = Field(ge=0.0, le=1.0)
    reliability: float = Field(ge=0.0, le=1.0)
    earliness: float = Field(ge=0.0, le=1.0)
    care_score: float = Field(ge=0.0, le=1.0)
    median_lead_time_days: float | None = None


class FmeaCitation(BaseModel):
    """Citação literal verificada da base técnica FMEA / O&M via Hybrid RAG."""

    doc_id: str
    section: str
    excerpt: str


class WorkOrderDraft(BaseModel):
    """Rascunho estruturado de Ordem de Serviço (CMMS / SAP PM) ancorado em FMEA e RDS-PP."""

    rds_pp_code: str
    maintenance_category: Literal["MINOR_REPAIR", "MAJOR_REPAIR", "MAJOR_REPLACEMENT", "INSPECTION"]
    priority_window_hours: int = Field(gt=0)
    recommended_crew_size: int = Field(ge=1)
    estimated_repair_hours: float = Field(ge=0.0)
    estimated_avoided_replacement_eur: float = Field(ge=0.0)
    title: str
    inspection_checklist: list[str] = Field(default_factory=list)


class CopilotDiagnosticReport(BaseModel):
    """Laudo operacional estruturado entregue pela Camada 3 (Agente O&M + Hybrid RAG) à UI."""

    wind_farm: str
    asset_id: int
    event_id: int
    timestamp: datetime
    subsystem_key: str
    subsystem_name_pt: str
    rds_pp_code: str
    severity: SeverityLevel
    criticality_score: int = Field(ge=0)
    estimated_earliness_days: float | None = None
    instrumentation_valid: bool
    root_cause_summary: str
    supporting_sensors: list[str]
    safety_interlocks: list[str] = Field(default_factory=list)
    work_order: WorkOrderDraft
    citations: list[FmeaCitation] = Field(default_factory=list)
