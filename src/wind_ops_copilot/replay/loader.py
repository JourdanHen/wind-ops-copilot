"""Carregador oficial e split cronológico anti-leakage do CARE to Compare v6."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pandas as pd

from wind_ops_copilot.registry import (
    DEFAULT_REGISTRY_PATH,
    WindFarmSpec,
    WindOpsRegistry,
    load_registry,
)

PROJECT_ROOT = DEFAULT_REGISTRY_PATH.parents[1]
STAT_ALIASES: dict[str, str] = {
    "average": "avg",
    "avg": "avg",
    "minimum": "min",
    "min": "min",
    "maximum": "max",
    "max": "max",
    "std_dev": "std",
    "std": "std",
    "standard_deviation": "std",
}


@dataclass(frozen=True)
class CareEventMetadata:
    """Metadados estruturados de um sub-dataset do CARE to Compare v6."""

    wind_farm: str
    event_id: int
    asset_id: int
    event_label: Literal["anomaly", "normal"]
    event_start: pd.Timestamp
    event_end: pd.Timestamp
    event_start_id: int
    event_end_id: int
    event_description: str
    subsystem_key: str


@dataclass
class CareEventSplit:
    """Partição cronológica estrita (fit / calibration / prediction) sem data leakage."""

    meta: CareEventMetadata
    farm_spec: WindFarmSpec
    fit_df: pd.DataFrame
    calibration_df: pd.DataFrame
    prediction_df: pd.DataFrame
    prediction_normal_mask: pd.Series
    sensor_columns: list[str]
    readable_name_map: dict[str, str]
    feature_descriptions: pd.DataFrame


def resolve_farm_dir(
    wind_farm: str = "A",
    data_root: Path | None = None,
    registry: WindOpsRegistry | None = None,
    prefer_samples: bool = False,
) -> Path:
    """Resolve o diretório do parque eólico (dados brutos completos ou fallback `data/samples/`)."""
    reg = registry or load_registry()
    if data_root is not None:
        candidate = data_root / f"Wind Farm {wind_farm}"
        if candidate.exists():
            return candidate
        if (data_root / "event_info.csv").exists():
            return data_root
        raise FileNotFoundError(f"Diretório de dados CARE não encontrado em {data_root}")

    raw_dir = PROJECT_ROOT / reg.raw_path / f"Wind Farm {wind_farm}"
    samples_dir = PROJECT_ROOT / reg.samples_path
    if not prefer_samples and raw_dir.exists() and (raw_dir / "event_info.csv").exists():
        return raw_dir
    if wind_farm == "A" and samples_dir.exists() and (samples_dir / "event_info.csv").exists():
        return samples_dir
    raise FileNotFoundError(
        f"Dados do Wind Farm {wind_farm} ausentes em {raw_dir} e {samples_dir}. "
        "Execute scripts/setup_care_resources.ps1."
    )


def load_feature_descriptions(
    wind_farm: str = "A",
    data_root: Path | None = None,
    registry: WindOpsRegistry | None = None,
    prefer_samples: bool = False,
) -> pd.DataFrame:
    """Carrega `feature_description.csv` padronizando tipos booleanos e unidades (`°`)."""
    farm_dir = resolve_farm_dir(wind_farm, data_root, registry, prefer_samples)
    df = pd.read_csv(farm_dir / "feature_description.csv", sep=";", encoding="utf-8", encoding_errors="replace")
    if "unit" in df.columns:
        df["unit"] = (
            df["unit"]
            .fillna("")
            .astype(str)
            .str.replace("\ufffd", "°", regex=False)
            .str.replace("ï¿½", "°", regex=False)
            .str.strip()
        )
    for bool_col in ("is_angle", "is_counter"):
        if bool_col in df.columns:
            df[bool_col] = df[bool_col].astype(str).str.strip().str.lower().isin(("true", "1"))
    return df


def build_readable_column_map(feature_desc: pd.DataFrame) -> dict[str, str]:
    """Mapeia nomes técnicos (`sensor_11_avg`) para rótulos legíveis (`Temperature in gearbox bearing... (avg)`)."""
    mapping: dict[str, str] = {}
    for _, row in feature_desc.iterrows():
        sensor = str(row["sensor_name"])
        desc = str(row["description"]).strip()
        stats_raw = [s.strip().lower() for s in str(row["statistics_type"]).split(",")]
        stats = [STAT_ALIASES[s] for s in stats_raw if s in STAT_ALIASES]
        for st in stats:
            mapping[f"{sensor}_{st}"] = f"{desc} ({st})"
        if stats == ["avg"]:
            mapping[sensor] = desc
    return mapping


def _infer_subsystem_from_description(desc: str, label: str) -> str:
    if label == "normal":
        return "NORMAL"
    low = desc.lower()
    if "transformer" in low or "transformator" in low:
        return "TRANSFORMER"
    if "gearbox" in low or "gear oil" in low:
        return "GEARBOX"
    if "hydraulic" in low or "pitch" in low:
        return "HYDRAULIC_GROUP"
    if any(
        kw in low
        for kw in (
            "converter",
            "umrichter",
            "cooling",
            "igbt",
            "inverter",
            "rcd ",
            "own consumption",
            "bk1120",
            "nc300",
        )
    ):
        return "CONVERTER_COOLING"
    if any(
        kw in low
        for kw in (
            "axis 1",
            "axis 2",
            "axis 3",
            "blade",
            "hub",
            "rotorbrake",
            "rotorbremse",
            "brake",
            "yaw",
        )
    ):
        return "HYDRAULIC_GROUP"
    if "bearing" in low or "generator" in low or "slip ring" in low:
        return "GENERATOR_BEARING"
    return "CONVERTER_COOLING"


def load_event_catalog(
    wind_farm: str = "A",
    data_root: Path | None = None,
    registry: WindOpsRegistry | None = None,
    prefer_samples: bool = False,
) -> list[CareEventMetadata]:
    """Carrega todos os eventos catalogados de um parque eólico a partir de `event_info.csv`."""
    reg = registry or load_registry()
    farm_dir = resolve_farm_dir(wind_farm, data_root, reg, prefer_samples)
    info_df = pd.read_csv(farm_dir / "event_info.csv", sep=";")
    asset_col = "asset_id" if "asset_id" in info_df.columns else "asset"

    events: list[CareEventMetadata] = []
    for _, row in info_df.iterrows():
        event_id = int(row["event_id"])
        label = str(row["event_label"]).strip().lower()
        desc = "" if pd.isna(row.get("event_description")) else str(row["event_description"]).strip()
        sub_spec = reg.resolve_wfa_subsystem_by_event(event_id) if wind_farm == "A" else None
        subsystem_key = (
            sub_spec.key
            if sub_spec is not None
            else _infer_subsystem_from_description(desc, label)
        )
        events.append(
            CareEventMetadata(
                wind_farm=wind_farm,
                event_id=event_id,
                asset_id=int(row[asset_col]),
                event_label="anomaly" if label == "anomaly" else "normal",
                event_start=pd.to_datetime(row["event_start"]),
                event_end=pd.to_datetime(row["event_end"]),
                event_start_id=int(row["event_start_id"]),
                event_end_id=int(row["event_end_id"]),
                event_description=desc,
                subsystem_key=subsystem_key,
            )
        )
    return events


def select_sensor_columns(
    available_columns: list[str],
    feature_desc: pd.DataFrame,
    metadata_columns: list[str],
    statistics: tuple[str, ...] | None = ("avg",),
    exclude_counters: bool = True,
) -> list[str]:
    """Seleciona colunas numéricas de sensores (excluindo metadados e contadores cumulativos `is_counter`)."""
    meta_set = set(metadata_columns)
    if statistics is None:
        return [c for c in available_columns if c not in meta_set]

    wanted_stats = {STAT_ALIASES[s.lower()] for s in statistics}
    avail_set = set(available_columns)
    selected: list[str] = []
    for _, row in feature_desc.iterrows():
        if exclude_counters and bool(row.get("is_counter", False)):
            continue
        sensor = str(row["sensor_name"])
        stats_raw = [s.strip().lower() for s in str(row["statistics_type"]).split(",")]
        row_stats = [STAT_ALIASES[s] for s in stats_raw if s in STAT_ALIASES]
        for st in row_stats:
            if st not in wanted_stats:
                continue
            if st == "avg" and sensor in avail_set and sensor not in selected:
                selected.append(sensor)
            stat_col = f"{sensor}_{st}"
            if stat_col in avail_set and stat_col not in selected:
                selected.append(stat_col)
    return [c for c in selected if c not in meta_set]


def load_event_dataframe(
    event_id: int,
    wind_farm: str = "A",
    data_root: Path | None = None,
    registry: WindOpsRegistry | None = None,
    prefer_samples: bool = False,
) -> pd.DataFrame:
    """Carrega o CSV bruto de um evento ordenado cronologicamente e sem timestamps duplicados."""
    reg = registry or load_registry()
    farm_dir = resolve_farm_dir(wind_farm, data_root, reg, prefer_samples)
    csv_path = farm_dir / "datasets" / f"{event_id}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo do evento {event_id} não encontrado em {csv_path}")

    df = pd.read_csv(csv_path, sep=";")
    df["time_stamp"] = pd.to_datetime(df["time_stamp"])
    df = df.sort_values(["time_stamp", "id"], kind="mergesort")
    df = df.drop_duplicates(subset=["time_stamp"], keep="first").reset_index(drop=True)
    return df


def load_event_chronological_split(
    event_id: int,
    wind_farm: str = "A",
    data_root: Path | None = None,
    registry: WindOpsRegistry | None = None,
    prefer_samples: bool = False,
    statistics: tuple[str, ...] | None = None,
    fit_ratio: float = 0.80,
    max_fit_rows: int | None = None,
    max_calibration_rows: int | None = None,
) -> CareEventSplit:
    """Carrega um evento e aplica divisão cronológica anti-leakage (`fit` / `calibration` / `prediction`).

    Regras de governança (Liu et al., 2026 & Fraunhofer IEE):
    - Apenas linhas com `train_test == "train"` e `status_type_id in farm.train_normal_status_ids`
      entram no ajuste (`fit_df`) e na calibração de limiar (`calibration_df`).
    - A fronteira entre `fit_df` e `calibration_df` é estritamente cronológica (`fit_df` precede
      `calibration_df`, que precede `prediction_df`).
    - Nenhuma linha de `prediction_df` é usada para estimar estatísticas de limpeza ou escala.
    """
    if not (0.5 <= fit_ratio < 1.0):
        raise ValueError(f"fit_ratio deve estar em [0.5, 1.0), recebido {fit_ratio}")

    reg = registry or load_registry()
    farm_spec = reg.wind_farms[wind_farm]
    catalog = load_event_catalog(wind_farm, data_root, reg, prefer_samples)
    meta_matches = [ev for ev in catalog if ev.event_id == event_id]
    if not meta_matches:
        raise KeyError(f"event_id={event_id} não encontrado no Wind Farm {wind_farm}")
    meta = meta_matches[0]

    feature_desc = load_feature_descriptions(wind_farm, data_root, reg, prefer_samples)
    df = load_event_dataframe(event_id, wind_farm, data_root, reg, prefer_samples)

    effective_stats = ("avg",) if (statistics is None and farm_spec.prefer_avg_statistics_only) else statistics
    if statistics is None and not farm_spec.prefer_avg_statistics_only:
        effective_stats = ("avg",)
    sensor_cols = select_sensor_columns(
        available_columns=list(df.columns),
        feature_desc=feature_desc,
        metadata_columns=reg.metadata_columns,
        statistics=effective_stats,
    )

    train_all = df[df["train_test"] == "train"].copy()
    prediction_df = df[df["train_test"] == "prediction"].copy().reset_index(drop=True)

    normal_train = train_all[train_all["status_type_id"].isin(farm_spec.train_normal_status_ids)].copy()
    normal_train = normal_train.reset_index(drop=True)
    if len(normal_train) < 10:
        raise ValueError(
            f"Evento {event_id} possui apenas {len(normal_train)} amostras normais de treino."
        )

    split_idx = max(1, min(len(normal_train) - 1, int(len(normal_train) * fit_ratio)))
    fit_df = normal_train.iloc[:split_idx].copy()
    calibration_df = normal_train.iloc[split_idx:].copy()

    if max_fit_rows is not None and len(fit_df) > max_fit_rows:
        fit_df = fit_df.iloc[-max_fit_rows:].copy()
    if max_calibration_rows is not None and len(calibration_df) > max_calibration_rows:
        calibration_df = calibration_df.iloc[:max_calibration_rows].copy()

    fit_df = fit_df.reset_index(drop=True)
    calibration_df = calibration_df.reset_index(drop=True)

    if farm_spec.ignore_normal_index_in_eval:
        pred_normal_mask = pd.Series(True, index=prediction_df.index, name="normal_index")
    else:
        pred_normal_mask = prediction_df["status_type_id"].isin(farm_spec.train_normal_status_ids)
        pred_normal_mask.name = "normal_index"

    return CareEventSplit(
        meta=meta,
        farm_spec=farm_spec,
        fit_df=fit_df,
        calibration_df=calibration_df,
        prediction_df=prediction_df,
        prediction_normal_mask=pred_normal_mask,
        sensor_columns=sensor_cols,
        readable_name_map=build_readable_column_map(feature_desc),
        feature_descriptions=feature_desc,
    )
