"""Carregador declarativo tipado de `configs/wind_farms_registry.yaml`.

Permite ativar novos subsistemas (ex.: CONVERTER_COOLING) ou expandir do Wind Farm A
para os parques offshore B e C apenas por configuração YAML + documento FMEA,
sem modificar código-fonte (alinhado ao princípio Open/Closed e Ponytail).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parents[2] / "configs" / "wind_farms_registry.yaml"


class WindFarmSpec(BaseModel):
    farm_id: str
    name: str
    enabled: bool = False
    mvp_phase: int = 1
    environment: str
    turbines_count: int
    asset_ids: list[int] = Field(default_factory=list)
    datasets_count: int
    anomaly_events_count: int
    normal_events_count: int
    total_columns: int
    sensor_features_count: int
    train_normal_status_ids: list[int] = Field(default_factory=lambda: [0, 2])
    ignore_normal_index_in_eval: bool = False
    prefer_avg_statistics_only: bool = False
    angle_sensors: list[str] = Field(default_factory=list)
    energy_integral_sensors: list[str] = Field(default_factory=list)
    known_noisy_minmaxstd_sensors: list[str] = Field(default_factory=list)


class SubsystemSpec(BaseModel):
    key: str
    code: str
    rds_pp_code: str
    name_en: str
    name_pt: str
    enabled: bool = False
    mvp_phase: int = 1
    default_severity: str
    wfa_event_ids: list[int] = Field(default_factory=list)
    demo_sample_event_id: int | None = None
    primary_sensors: list[str] = Field(default_factory=list)
    physical_signature: str
    fmea_file: str | None = None
    om_benchmark_eur: dict[str, float] = Field(default_factory=dict)
    om_repair_hours: dict[str, float] = Field(default_factory=dict)


class WindOpsRegistry(BaseModel):
    dataset_name: str
    dataset_version: str
    zenodo_record_id: str
    concept_doi: str
    version_doi: str
    raw_path: str
    samples_path: str
    sampling_interval_minutes: int
    metadata_columns: list[str]
    care_benchmark: dict[str, Any]
    alarm_gate: dict[str, Any]
    wind_farms: dict[str, WindFarmSpec]
    subsystems: dict[str, SubsystemSpec]

    @property
    def active_wind_farms(self) -> dict[str, WindFarmSpec]:
        return {fid: spec for fid, spec in self.wind_farms.items() if spec.enabled}

    @property
    def active_subsystems(self) -> dict[str, SubsystemSpec]:
        return {key: spec for key, spec in self.subsystems.items() if spec.enabled}

    def resolve_wfa_subsystem_by_event(self, event_id: int) -> SubsystemSpec | None:
        """Localiza o subsistema catalogado para um `event_id` do Wind Farm A."""
        for spec in self.subsystems.values():
            if event_id in spec.wfa_event_ids:
                return spec
        return None


def load_registry(path: Path = DEFAULT_REGISTRY_PATH) -> WindOpsRegistry:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    ds = raw["dataset"]
    farms = {
        str(fid): WindFarmSpec(farm_id=str(fid), **spec)
        for fid, spec in raw["wind_farms"].items()
    }
    subsystems = {
        str(key): SubsystemSpec(key=str(key), **spec)
        for key, spec in raw["subsystems"].items()
    }
    return WindOpsRegistry(
        dataset_name=ds["name"],
        dataset_version=str(ds["version"]),
        zenodo_record_id=str(ds["zenodo_record_id"]),
        concept_doi=ds["concept_doi"],
        version_doi=ds["version_doi"],
        raw_path=ds["raw_path"],
        samples_path=ds["samples_path"],
        sampling_interval_minutes=int(ds["sampling_interval_minutes"]),
        metadata_columns=list(ds["metadata_columns"]),
        care_benchmark=dict(raw["care_benchmark"]),
        alarm_gate=dict(raw["alarm_gate"]),
        wind_farms=farms,
        subsystems=subsystems,
    )
