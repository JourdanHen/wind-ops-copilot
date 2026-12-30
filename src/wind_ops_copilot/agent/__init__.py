"""Camada 3 — Agente de Diagnóstico O&M + Hybrid RAG (BM25 + Dense RRF) sobre FMEAs."""

from wind_ops_copilot.agent.copilot import WindOpsCopilot
from wind_ops_copilot.agent.rag import (
    FmeaChunk,
    HybridFmeaIndex,
    RetrievedFmeaChunk,
    parse_fmea_markdown,
)
from wind_ops_copilot.agent.tools import (
    MANDATORY_SAFETY_CLAUSE,
    explain_arcana_root_cause,
    inspect_scada_quality,
    retrieve_fmea_procedure,
    verify_report_compliance,
)

__all__ = [
    "MANDATORY_SAFETY_CLAUSE",
    "FmeaChunk",
    "HybridFmeaIndex",
    "RetrievedFmeaChunk",
    "WindOpsCopilot",
    "explain_arcana_root_cause",
    "inspect_scada_quality",
    "parse_fmea_markdown",
    "retrieve_fmea_procedure",
    "verify_report_compliance",
]
