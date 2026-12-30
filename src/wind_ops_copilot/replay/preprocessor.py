"""Pré-processamento físico e auditoria de qualidade SCADA (anti-leakage)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from wind_ops_copilot.registry import WindFarmSpec
from wind_ops_copilot.schemas import ScadaQualityStatus


def audit_scada_quality(
    df: pd.DataFrame,
    sensor_columns: list[str],
    max_missing_ratio: float = 0.20,
    min_std: float = 1e-8,
) -> ScadaQualityStatus:
    """Audita integridade de sinais SCADA (NaN, sensores congelados e Issues 1–4 de Min/Max/Std).

    Detecta as 4 anomalias documentadas no CARE to Compare v6 (Zenodo 15846963):
    - Issue 1: `std > (max - min) / 2` (violação da desigualdade de Popoviciu)
    - Issue 2: `min > avg`
    - Issue 3: `max < avg`
    - Issue 4: `min == max == std == 0` enquanto `avg != 0`
    """
    present = [c for c in sensor_columns if c in df.columns]
    if not present or df.empty:
        return ScadaQualityStatus(
            missing_ratio=1.0,
            is_telemetry_reliable=False,
            notes="Janela SCADA vazia ou sem colunas de sensores.",
        )

    sub = df[present]
    missing_per_col = sub.isna().mean()
    overall_missing = float(sub.isna().to_numpy().mean())
    high_missing = [col for col, ratio in missing_per_col.items() if float(ratio) > max_missing_ratio]

    frozen: list[str] = []
    for col in present:
        vals = sub[col].dropna()
        if len(vals) >= 2 and float(vals.std(ddof=0)) <= min_std:
            frozen.append(col)

    # Checagem das Issues 1-4 em grupos que possuem avg + min/max/std no DataFrame
    inconsistent: list[str] = []
    bases = sorted(
        {
            col[: -len("_avg")]
            for col in df.columns
            if col.endswith("_avg")
            and f"{col[:-4]}_min" in df.columns
            and f"{col[:-4]}_max" in df.columns
            and f"{col[:-4]}_std" in df.columns
        }
    )
    tol = 1e-4
    for base in bases:
        avg_v = df[f"{base}_avg"].to_numpy(dtype=float)
        min_v = df[f"{base}_min"].to_numpy(dtype=float)
        max_v = df[f"{base}_max"].to_numpy(dtype=float)
        std_v = df[f"{base}_std"].to_numpy(dtype=float)
        valid = np.isfinite(avg_v) & np.isfinite(min_v) & np.isfinite(max_v) & np.isfinite(std_v)
        if not np.any(valid):
            continue
        av, mn, mx, sd = avg_v[valid], min_v[valid], max_v[valid], std_v[valid]
        issue1 = sd > ((mx - mn) * 0.5 + tol)
        issue2 = mn > (av + tol)
        issue3 = mx < (av - tol)
        issue4 = (mn == 0.0) & (mx == 0.0) & (sd == 0.0) & (np.abs(av) > tol)
        bad_frac = float(np.mean(issue1 | issue2 | issue3 | issue4))
        if bad_frac > 0.05:
            inconsistent.append(base)

    is_reliable = overall_missing <= max_missing_ratio and len(high_missing) == 0
    notes_parts: list[str] = []
    if high_missing:
        notes_parts.append(f"{len(high_missing)} sensores com >{int(max_missing_ratio * 100)}% NaN")
    if frozen:
        notes_parts.append(f"{len(frozen)} sensores constantes/congelados")
    if inconsistent:
        if len(inconsistent) > 5:
            notes_parts.append(
                f"Min/Max/Std ruidosos em {len(inconsistent)} canais brutos (mitigado: pipeline Avg-only)"
            )
        else:
            notes_parts.append(f"Min/Max/Std implausíveis (>5%) em: {', '.join(inconsistent)}")

    return ScadaQualityStatus(
        missing_ratio=round(overall_missing, 6),
        high_missing_sensors=high_missing,
        frozen_sensors=frozen,
        minmaxstd_inconsistent_sensors=inconsistent,
        is_telemetry_reliable=is_reliable,
        notes="; ".join(notes_parts) if notes_parts else "Telemetria SCADA íntegra.",
    )


class ScadaPreprocessor:
    """Transformador físico stateful ajustado exclusivamente no bloco `fit` (anti-leakage).

    Etapas aplicadas em ordem determinística:
    1. Descarta canais com `> max_missing_ratio` de `NaN` ou variância nula em `fit_df`.
    2. Projeta sensores angulares (`is_angle == True`, ex.: `sensor_1, 2, 5, 42`) em `(sin θ, cos θ)`
       eliminando a descontinuidade `0° ≡ 360°`.
    3. Imputa `NaN` remanescentes usando a mediana do bloco `fit`.
    4. Padroniza (`z-score`) com média e desvio-padrão calculados estritamente em `fit_df`.
    """

    def __init__(
        self,
        farm_spec: WindFarmSpec,
        sensor_columns: list[str],
        max_missing_ratio: float = 0.20,
        min_std: float = 1e-6,
        drop_noisy_minmaxstd: bool = True,
    ) -> None:
        self.farm_spec = farm_spec
        self.raw_sensor_columns = list(sensor_columns)
        self.max_missing_ratio = max_missing_ratio
        self.min_std = min_std
        self.drop_noisy_minmaxstd = drop_noisy_minmaxstd

        self.kept_raw_columns_: list[str] = []
        self.dropped_columns_: list[str] = []
        self.angle_columns_: list[str] = []
        self.feature_names_out_: list[str] = []
        self.feature_to_base_sensor_: dict[str, str] = {}
        self.medians_: pd.Series | None = None
        self.means_: pd.Series | None = None
        self.stds_: pd.Series | None = None
        self._fitted: bool = False

    def _is_angle_column(self, col: str) -> bool:
        return any(col == ang or col == f"{ang}_avg" for ang in self.farm_spec.angle_sensors)

    def _is_noisy_minmaxstd_column(self, col: str) -> bool:
        return any(
            col in (f"{s}_min", f"{s}_max", f"{s}_std")
            for s in self.farm_spec.known_noisy_minmaxstd_sensors
        )

    def _expand_angles(self, df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
        out: dict[str, np.ndarray] = {}
        for col in cols:
            vals = df[col].to_numpy(dtype=float)
            if col in self.angle_columns_:
                rad = np.deg2rad(vals)
                out[f"{col}__sin"] = np.sin(rad)
                out[f"{col}__cos"] = np.cos(rad)
            else:
                out[col] = vals
        return pd.DataFrame(out, index=df.index)

    def fit(self, fit_df: pd.DataFrame) -> ScadaPreprocessor:
        """Ajusta seleção de colunas, medianas e parâmetros de escala apenas em `fit_df`."""
        kept: list[str] = []
        dropped: list[str] = []
        angles: list[str] = []

        for col in self.raw_sensor_columns:
            if col not in fit_df.columns:
                dropped.append(col)
                continue
            if self.drop_noisy_minmaxstd and self._is_noisy_minmaxstd_column(col):
                dropped.append(col)
                continue
            series = fit_df[col]
            missing_frac = float(series.isna().mean())
            if missing_frac > self.max_missing_ratio:
                dropped.append(col)
                continue
            std_val = float(series.dropna().std(ddof=0)) if series.notna().sum() >= 2 else 0.0
            if not np.isfinite(std_val) or std_val <= self.min_std:
                dropped.append(col)
                continue
            kept.append(col)
            if self._is_angle_column(col):
                angles.append(col)

        self.kept_raw_columns_ = kept
        self.dropped_columns_ = dropped
        self.angle_columns_ = angles

        expanded = self._expand_angles(fit_df, kept)
        medians = expanded.median(axis=0).fillna(0.0)
        filled = expanded.fillna(medians)
        means = filled.mean(axis=0)
        stds = filled.std(axis=0, ddof=0).replace(0.0, 1.0)
        stds = stds.where(stds > self.min_std, 1.0)

        self.feature_names_out_ = list(expanded.columns)
        self.feature_to_base_sensor_ = {
            feat: feat.rsplit("__", 1)[0] if feat.endswith(("__sin", "__cos")) else feat
            for feat in self.feature_names_out_
        }
        self.medians_ = medians
        self.means_ = means
        self.stds_ = stds
        self._fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transforma qualquer bloco (`fit`, `calibration`, `prediction`) usando só parâmetros do `fit`."""
        if not self._fitted or self.medians_ is None or self.means_ is None or self.stds_ is None:
            raise RuntimeError("ScadaPreprocessor precisa executar fit() antes de transform().")

        expanded = self._expand_angles(df, self.kept_raw_columns_)
        filled = expanded.fillna(self.medians_)
        scaled = (filled - self.means_) / self.stds_
        return scaled[self.feature_names_out_]

    def fit_transform(self, fit_df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(fit_df).transform(fit_df)
