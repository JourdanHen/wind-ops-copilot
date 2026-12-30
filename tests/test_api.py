"""Testes da Camada 4A (API FastAPI REST + SSE) do Wind Ops Copilot."""

from __future__ import annotations

from fastapi.testclient import TestClient

from wind_ops_copilot.api.app import app

client = TestClient(app)


def test_api_health_benchmark_and_scenarios() -> None:
    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    body = res_health.json()
    assert body["status"] == "ok"
    assert "A" in body["active_wind_farms"]
    assert "CONVERTER_COOLING" in body["active_subsystems"]
    assert body["care_score_wfa"] == 0.6014

    res_farms = client.get("/api/farms")
    assert res_farms.status_code == 200
    farms = {f["farm_id"]: f for f in res_farms.json()["farms"]}
    assert set(farms.keys()) == {"A", "B", "C"}
    assert farms["A"]["has_local_data"] is True

    res_bench = client.get("/api/benchmark?wind_farm=A")
    assert res_bench.status_code == 200
    assert "autoencoder_rmse" in res_bench.json()["models"]

    res_scen = client.get("/api/scenarios?wind_farm=A")
    assert res_scen.status_code == 200
    scenarios = res_scen.json()["scenarios"]
    assert len(scenarios) == 5
    assert {s["event_id"] for s in scenarios} == {10, 0, 45, 68, 13}
    assert {s["turbine_code"] for s in scenarios} == {"A-WTG-00", "A-WTG-10", "A-WTG-11", "A-WTG-13", "A-WTG-21"}

    # Parque B sem CSVs locais responde de forma limpa (não quebra)
    res_b = client.get("/api/scenarios?wind_farm=B")
    assert res_b.status_code == 200
    assert res_b.json()["wind_farm"] == "B"

    # FMEA-05 (CONVERTER_COOLING) indexado e servível via API
    res_fmea5 = client.get("/api/fmea/FMEA-05")
    assert res_fmea5.status_code == 200
    assert "MKY10" in res_fmea5.json()["markdown"]


def test_api_timeline_fmea_drawer_and_sse_stream() -> None:
    res_tl = client.get("/api/scenarios/0/timeline")
    assert res_tl.status_code == 200
    tl = res_tl.json()
    assert tl["meta"]["event_id"] == 0
    assert tl["meta"]["subsystem_key"] == "GENERATOR_BEARING"
    assert len(tl["points"]) >= 20
    assert len(tl["arcana_comparison"]) >= 4
    assert tl["report"]["rds_pp_code"] in ("MKA10", "WT-00")

    res_fmea = client.get("/api/fmea/FMEA-01")
    assert res_fmea.status_code == 200
    assert "FMEA-01" in res_fmea.json()["markdown"]
    assert "§3.1" in res_fmea.json()["meta"]["sections"]

    res_404 = client.get("/api/fmea/FMEA-99")
    assert res_404.status_code == 404

    with client.stream("GET", "/api/stream?event_id=0&max_steps=8&delay_ms=0") as resp:
        assert resp.status_code == 200
        raw_text = "".join(resp.iter_text())
        assert "event: telemetry" in raw_text
        assert "event: diagnostic" in raw_text
