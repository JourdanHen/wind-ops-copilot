"""ARCANA (Anomaly Root Cause Analysis) em NumPy puro (Roelofs et al., 2021).

Minimiza a função de perda esparsa sobre a entrada corrigida `x_corr = x + x_bias`
com os pesos do `AutoencoderNBM` congelados:

    Loss(x_bias) = (1 - alpha) * 0.5 * mean((AE(x_corr) - x_corr)^2) + alpha * mean(|x_bias|)

Suporta mascaramento de variáveis exógenas/ambientais (`freeze_exogenous=True`, equivalente
às `conditional_features` do `EnergyFaultDetector`), mantendo vento, direção do vento,
temperatura ambiente e tensão da rede fixos (`x_bias = 0`) para isolar o componente interno.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

from wind_ops_copilot.detection.nbm_model import AutoencoderNBM
from wind_ops_copilot.registry import WindOpsRegistry
from wind_ops_copilot.replay.preprocessor import ScadaPreprocessor
from wind_ops_copilot.schemas import ArcanaSensorAttribution

# Variáveis exógenas de contorno (meteorologia, rede externa e integrais desconectadas)
EXOGENOUS_SENSOR_PREFIXES: tuple[str, ...] = (
    "wind_speed_",
    "sensor_0_",   # Ambient temperature
    "sensor_1_",   # Wind absolute direction
    "sensor_2_",   # Wind relative direction
    "sensor_26_",  # Grid frequency
    "sensor_31_",  # Grid reactive power (noisy Min/Max/Std)
    "sensor_32_",  # Grid phase 1 voltage
    "sensor_33_",  # Grid phase 2 voltage
    "sensor_34_",  # Grid phase 3 voltage
    "sensor_42_",  # Nacelle direction (segue vento)
    "sensor_44",   # Active power - generator disconnected
    "sensor_45",   # Active energy 10-min integral (delta)
    "sensor_47",   # Reactive power - generator disconnected
    "sensor_48",   # Reactive energy 10-min integral (delta)
    "sensor_50",   # Total active energy 10-min integral
    "sensor_51",   # Total reactive energy 10-min integral
    "power_29_",   # Possible grid active power (setpoint/curtailment)
    "reactive_power_27_",
    "reactive_power_28_",
)


class ArcanaExplainer:
    """Otimizador ARCANA via backpropagation analítico + Adam sobre `AutoencoderNBM`."""

    def __init__(
        self,
        model: AutoencoderNBM,
        alpha: float = 0.80,
        num_iter: int = 250,
        learning_rate: float = 0.002,
        init_x_bias: str = "recon",
        max_samples: int = 256,
    ) -> None:
        if not (0.0 < alpha < 1.0):
            raise ValueError(f"alpha deve estar em (0, 1), recebido {alpha}")
        if init_x_bias not in ("recon", "zero"):
            raise ValueError(f"init_x_bias inválido: {init_x_bias!r}")
        self.model = model
        self.alpha = float(alpha)
        self.num_iter = int(num_iter)
        self.learning_rate = float(learning_rate)
        self.init_x_bias = init_x_bias
        self.max_samples = int(max_samples)

    def _select_samples(self, x_scaled: np.ndarray) -> np.ndarray:
        """Seleciona até `max_samples` timestamps com maior erro de reconstrução."""
        x = np.asarray(x_scaled, dtype=float)
        if x.ndim == 1:
            x = x[None, :]
        if len(x) <= self.max_samples:
            return x
        recon_err = self.model.reconstruct(x) - x
        rmse = np.sqrt(np.mean(recon_err**2, axis=1))
        top_idx = np.argsort(rmse)[-self.max_samples :]
        return x[np.sort(top_idx)]

    def optimize_bias(
        self,
        x_scaled: np.ndarray,
        trainable_mask: np.ndarray | None = None,
    ) -> tuple[np.ndarray, dict[str, float]]:
        """Otimiza `x_bias` via Adam minimizando a perda L2 + L1 do ARCANA (Eq. 4)."""
        x = self._select_samples(x_scaled)
        mask = (
            np.asarray(trainable_mask, dtype=float)[None, :]
            if trainable_mask is not None
            else np.ones((1, x.shape[1]), dtype=float)
        )

        if self.init_x_bias == "recon":
            x_bias = (self.model.reconstruct(x) - x) * mask
        else:
            x_bias = np.zeros_like(x)

        m = np.zeros_like(x_bias)
        v = np.zeros_like(x_bias)
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        n_elem = float(x_bias.size)

        loss_recon = 0.0
        loss_l1 = 0.0
        loss_total = 0.0

        for step in range(1, self.num_iter + 1):
            x_corr = x + x_bias
            _, grad_recon = self.model.forward_and_input_grad(x_corr)
            grad_l1 = np.sign(x_bias) / n_elem
            grad = ((1.0 - self.alpha) * grad_recon + self.alpha * grad_l1) * mask

            m = beta1 * m + (1.0 - beta1) * grad
            v = beta2 * v + (1.0 - beta2) * (grad * grad)
            m_hat = m / (1.0 - beta1**step)
            v_hat = v / (1.0 - beta2**step)
            x_bias = (x_bias - self.learning_rate * m_hat / (np.sqrt(v_hat) + eps)) * mask

            if step == self.num_iter:
                x_corr_final = x + x_bias
                x_hat_final = self.model.reconstruct(x_corr_final)
                loss_recon = float(0.5 * np.mean((x_hat_final - x_corr_final) ** 2))
                loss_l1 = float(np.mean(np.abs(x_bias)))
                loss_total = (1.0 - self.alpha) * loss_recon + self.alpha * loss_l1

        return x_bias, {
            "loss_recon": round(loss_recon, 6),
            "loss_l1": round(loss_l1, 6),
            "loss_total": round(loss_total, 6),
        }

    @staticmethod
    def aggregate_importances(
        values: np.ndarray,
        feature_names: list[str],
        feature_to_base_sensor: dict[str, str] | None = None,
    ) -> dict[str, float]:
        """Agrega `mean(|values|)` por sensor-base (média do par `__sin`/`__cos`) e normaliza para soma 1."""
        mean_abs = np.mean(np.abs(values), axis=0)
        grouped_vals: dict[str, list[float]] = {}
        for feat, val in zip(feature_names, mean_abs, strict=True):
            base = feature_to_base_sensor.get(feat, feat) if feature_to_base_sensor else feat
            grouped_vals.setdefault(base, []).append(float(val))
        grouped = {k: float(np.mean(vs)) for k, vs in grouped_vals.items()}
        total = sum(grouped.values())
        if total <= 1e-12:
            return {k: 0.0 for k in grouped}
        return {k: v / total for k, v in grouped.items()}

    def raw_error_importances(
        self,
        x_scaled: np.ndarray,
        feature_names: list[str],
        feature_to_base_sensor: dict[str, str] | None = None,
        trainable_mask: np.ndarray | None = None,
    ) -> dict[str, float]:
        """Baseline sem ARCANA: erro de reconstrução bruto normalizado (sujeito a *smearing*)."""
        x = self._select_samples(x_scaled)
        raw_err = self.model.reconstruct(x) - x
        if trainable_mask is not None:
            raw_err = raw_err * np.asarray(trainable_mask, dtype=float)[None, :]
        return self.aggregate_importances(raw_err, feature_names, feature_to_base_sensor)

    @staticmethod
    def infer_subsystem(
        sensor_importances: dict[str, float],
        registry: WindOpsRegistry,
    ) -> str:
        """Mapeia importâncias ARCANA para o subsistema ativo mais provável (RDS-PP)."""
        fault_subsystems = {
            k: spec for k, spec in registry.active_subsystems.items() if k != "NORMAL"
        }
        sensor_freq: Counter[str] = Counter()
        for spec in fault_subsystems.values():
            for s in spec.primary_sensors:
                sensor_freq[s] += 1

        scores: dict[str, float] = {}
        for key, spec in fault_subsystems.items():
            total = 0.0
            for s in spec.primary_sensors:
                imp = sensor_importances.get(s, 0.0)
                weight = 1.5 if sensor_freq[s] == 1 else 0.5
                total += imp * weight
            scores[key] = total

        best_key = max(scores, key=lambda k: scores[k], default="NORMAL")
        if scores.get(best_key, 0.0) <= 0.0:
            return "NORMAL"
        return best_key

    @staticmethod
    def _sensor_meta_lookup(
        feature_descriptions: pd.DataFrame | None,
    ) -> dict[str, tuple[str, str]]:
        """Mapeia nome do sensor-base -> `(description, unit)` a partir de `feature_description.csv`."""
        if feature_descriptions is None or feature_descriptions.empty:
            return {}
        lookup: dict[str, tuple[str, str]] = {}
        for _, row in feature_descriptions.iterrows():
            base = str(row.get("sensor_name", "")).strip()
            desc = str(row.get("description", base)).strip()
            unit_raw = str(row.get("unit", "")).strip() if pd.notna(row.get("unit")) else ""
            unit = unit_raw.replace("\ufffd", "°").replace("ï¿½", "°")
            if not base:
                continue
            lookup[base] = (desc, unit)
            for suffix in ("_avg", "_min", "_max", "_std"):
                lookup[f"{base}{suffix}"] = (desc, unit)
        return lookup

    @staticmethod
    def _resolve_exogenous_and_ambient(
        feature_descriptions: pd.DataFrame | None,
        feat_names: list[str],
        default_ambient_col: str = "sensor_0_avg",
    ) -> tuple[set[str], str]:
        """Identifica features exógenas (vento/ambiente/rede/contadores) e coluna de temperatura ambiente."""
        exog_prefixes = set(EXOGENOUS_SENSOR_PREFIXES)
        exog_exact: set[str] = set()
        ambient_candidates: list[str] = []

        if feature_descriptions is not None and not feature_descriptions.empty:
            exog_prefixes = {"wind_speed_"}
            exog_keywords = (
                "wind speed",
                "windspeed",
                "wind direction",
                "wind absolute",
                "wind relative",
                "ambient temperature",
                "outside temperature",
                "external air pressure",
                "nacelle air pressure",
                "nacelle direction",
                "grid frequency",
                "mains frequency",
                "grid voltage",
                "grid phase",
                "averaged voltage in phase",
                "rms voltage phase",
                "rms voltage l",
                "available power",
                "possible grid",
                "active power - generator disconnected",
                "reactive power - generator disconnected",
            )
            for _, row in feature_descriptions.iterrows():
                base = str(row.get("sensor_name", "")).strip()
                desc_low = str(row.get("description", "")).strip().lower()
                unit_low = str(row.get("unit", "")).strip().lower() if pd.notna(row.get("unit")) else ""
                is_cnt = bool(row.get("is_counter", False))
                if not base:
                    continue
                if desc_low in ("ambient temperature", "outside temperature", "nacelle outside temperature"):
                    ambient_candidates.insert(
                        0 if desc_low == "ambient temperature" else len(ambient_candidates),
                        f"{base}_avg",
                    )
                is_energy_integral = unit_low in ("wh", "kwh", "varh", "kvarh")
                if (
                    is_cnt
                    or is_energy_integral
                    or base.startswith("reactive_power_")
                    or "reactive power" in desc_low
                    or any(kw in desc_low for kw in exog_keywords)
                ):
                    exog_prefixes.add(f"{base}_")
                    exog_exact.add(base)

        frozen = {
            f
            for f in feat_names
            if f in exog_exact or any(f.startswith(p) for p in exog_prefixes)
        }
        ambient_col = ambient_candidates[0] if ambient_candidates else default_ambient_col
        return frozen, ambient_col

    @staticmethod
    def _infer_subsystem_from_metadata(
        sensor_importances: dict[str, float],
        meta: dict[str, tuple[str, str]],
    ) -> str:
        """Fallback semântico para parques offshore cujos IDs diferem do WF-A."""
        scores = {
            "GEARBOX": 0.0,
            "TRANSFORMER": 0.0,
            "HYDRAULIC_GROUP": 0.0,
            "CONVERTER_COOLING": 0.0,
            "GENERATOR_BEARING": 0.0,
        }
        for sensor_name, imp in sorted(sensor_importances.items(), key=lambda kv: kv[1], reverse=True)[:8]:
            desc_low = meta.get(sensor_name, (sensor_name, ""))[0].lower()
            if "gearbox" in desc_low or "planetary" in desc_low or "gear oil" in desc_low:
                scores["GEARBOX"] += imp
            elif "transformer" in desc_low or "transformator" in desc_low:
                scores["TRANSFORMER"] += imp
            elif any(k in desc_low for k in ("hydraulic", "pitch", "axis ", "blade", "rotor brake", "yaw")):
                scores["HYDRAULIC_GROUP"] += imp
            elif any(k in desc_low for k in ("converter", "inverter", "dc link", "water", "cabinet")):
                scores["CONVERTER_COOLING"] += imp
            elif any(k in desc_low for k in ("bearing", "stator", "slip ring", "drive train")):
                scores["GENERATOR_BEARING"] += imp
        best = max(scores, key=lambda k: scores[k])
        return best if scores[best] > 0.0 else "NORMAL"

    def explain_window(
        self,
        x_scaled: np.ndarray,
        preprocessor: ScadaPreprocessor,
        raw_window_df: pd.DataFrame | None = None,
        feature_descriptions: pd.DataFrame | None = None,
        registry: WindOpsRegistry | None = None,
        top_k: int = 5,
        ambient_col: str | None = None,
        sampling_minutes: int = 10,
        freeze_exogenous: bool = True,
    ) -> tuple[list[ArcanaSensorAttribution], str, dict[str, float]]:
        """Executa ARCANA em uma janela anômala e retorna atribuições físicas + subsistema inferido."""
        x = self._select_samples(x_scaled)
        feat_names = preprocessor.feature_names_out_
        feat_to_base = preprocessor.feature_to_base_sensor_

        frozen_feats, auto_ambient_col = self._resolve_exogenous_and_ambient(
            feature_descriptions,
            feat_names,
            default_ambient_col=ambient_col or "sensor_0_avg",
        )
        effective_ambient_col = ambient_col or auto_ambient_col

        trainable_mask: np.ndarray | None = None
        if freeze_exogenous:
            mask_arr = np.array([f not in frozen_feats for f in feat_names], dtype=bool)
            if mask_arr.any():
                trainable_mask = mask_arr

        x_bias, _ = self.optimize_bias(x, trainable_mask=trainable_mask)
        arcana_imp = self.aggregate_importances(x_bias, feat_names, feat_to_base)
        raw_imp = self.raw_error_importances(x, feat_names, feat_to_base, trainable_mask=trainable_mask)

        mean_bias_by_feat = dict(zip(feat_names, np.mean(x_bias, axis=0), strict=True))
        mean_recon_by_feat = dict(zip(feat_names, np.mean(self.model.reconstruct(x), axis=0), strict=True))
        meta = self._sensor_meta_lookup(feature_descriptions)
        angle_bases = set(preprocessor.angle_columns_)

        ambient_mean: float | None = None
        if raw_window_df is not None and effective_ambient_col in raw_window_df.columns:
            amb_vals = raw_window_df[effective_ambient_col].dropna()
            if not amb_vals.empty:
                ambient_mean = float(amb_vals.mean())

        ranked_sensors = sorted(arcana_imp.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        attributions: list[ArcanaSensorAttribution] = []

        for sensor_name, imp in ranked_sensors:
            desc, unit = meta.get(sensor_name, (sensor_name, ""))
            is_angle = sensor_name in angle_bases or unit == "°"

            if sensor_name in mean_bias_by_feat:
                bias_val = float(mean_bias_by_feat[sensor_name])
                expected_val: float | None = None
                if preprocessor.means_ is not None and preprocessor.stds_ is not None:
                    expected_val = round(
                        float(
                            mean_recon_by_feat[sensor_name] * preprocessor.stds_[sensor_name]
                            + preprocessor.means_[sensor_name]
                        ),
                        3,
                    )
            else:
                sin_b = float(mean_bias_by_feat.get(f"{sensor_name}__sin", 0.0))
                cos_b = float(mean_bias_by_feat.get(f"{sensor_name}__cos", 0.0))
                bias_val = float(np.hypot(sin_b, cos_b))
                expected_val = None

            obs_val: float | None = None
            thermal_delta: float | None = None
            trend_day: float | None = None

            if raw_window_df is not None and sensor_name in raw_window_df.columns:
                series = raw_window_df[sensor_name].dropna()
                if not series.empty:
                    obs_val = round(float(series.mean()), 3)
                    is_temp = "°c" in unit.lower() or "temp" in desc.lower()
                    if is_temp and ambient_mean is not None:
                        thermal_delta = round(obs_val - ambient_mean, 2)
                    # Calcula tendência real usando time_stamp (evita distorção em janelas não-contíguas)
                    if not is_angle and len(series) >= 2:
                        if "time_stamp" in raw_window_df.columns:
                            ts_sub = pd.to_datetime(raw_window_df.loc[series.index, "time_stamp"])
                            t_days = (ts_sub - ts_sub.iloc[0]).dt.total_seconds().to_numpy(dtype=float) / 86400.0
                        else:
                            t_days = np.arange(len(series), dtype=float) * (sampling_minutes / 1440.0)
                        if t_days[-1] > 1e-3:
                            slope = float(np.polyfit(t_days, series.to_numpy(dtype=float), 1)[0])
                            trend_day = round(slope, 3)

            attributions.append(
                ArcanaSensorAttribution(
                    sensor_name=sensor_name,
                    description=desc,
                    unit=unit,
                    arcana_importance=round(min(1.0, max(0.0, float(imp))), 4),
                    arcana_bias=round(bias_val, 4),
                    observed_value=obs_val,
                    expected_normal_value=expected_val,
                    thermal_delta_vs_ambient=thermal_delta,
                    trend_per_day=trend_day,
                )
            )

        inferred = self.infer_subsystem(arcana_imp, registry) if registry is not None else "NORMAL"
        if inferred == "NORMAL" and meta:
            inferred = self._infer_subsystem_from_metadata(arcana_imp, meta)
        return attributions, inferred, raw_imp
