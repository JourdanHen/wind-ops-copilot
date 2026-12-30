"""Implementação auditada do benchmark oficial CARE Score e Criticality (Gück et al., 2024).

Alinhada linha a linha à Eq. 4–5, ao Algoritmo 1 de `Criticality` e à classe `CAREScore`
do toolkit oficial `AEFDI/EnergyFaultDetector` (Fraunhofer IEE), sem dependência de TensorFlow:
- Coverage (C): F_0.5 ponto a ponto em eventos anômalos
- Accuracy (A): acurácia em eventos normais (peso DOBRADO = 2.0 na média ponderada)
- Reliability (R): F_0.5 em nível de evento via max(Criticality) >= 72
- Earliness (E): Weighted Score (WS) linear por partes premiando detecção precoce
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, fbeta_score

from wind_ops_copilot.schemas import CareBenchmarkSummary


def calculate_criticality(
    anomalies: pd.Series,
    normal_idx: pd.Series | None = None,
    max_criticality: int | None = None,
) -> pd.Series:
    """Algoritmo 1 de Gück et al. (2024): acumulador discreto de criticidade.

    - Se operação normal e anomalia prevista: `c_t = c_{t-1} + 1`
    - Se operação normal e sem anomalia prevista: `c_t = max(0, c_{t-1} - 1)`
    - Se operação não-normal (`normal_idx == False`): `c_t = c_{t-1}` (ignorado)
    """
    anom_arr = anomalies.to_numpy(dtype=bool)
    if normal_idx is None:
        norm_arr = np.ones(len(anom_arr), dtype=bool)
    else:
        norm_arr = normal_idx.reindex(anomalies.index, fill_value=True).to_numpy(dtype=bool)

    crit = np.zeros(len(anom_arr), dtype=np.int64)
    current = 0
    for i in range(len(anom_arr)):
        if norm_arr[i]:
            if anom_arr[i]:
                current += 1
                if max_criticality is not None and current > max_criticality:
                    current = max_criticality
            else:
                current = max(0, current - 1)
        crit[i] = current

    return pd.Series(crit, index=anomalies.index, name="criticality")


class CAREScorer:
    """Avaliador oficial do CARE Score sobre eventos de um ou mais parques eólicos."""

    def __init__(
        self,
        coverage_beta: float = 0.5,
        reliability_beta: float = 0.5,
        coverage_w: float = 1.0,
        accuracy_w: float = 2.0,
        earliness_w: float = 1.0,
        reliability_w: float = 1.0,
        criticality_threshold: int = 72,
        ws_start_of_descend: tuple[int, int] = (1, 4),
        normal_accuracy_floor: float = 0.50,
    ) -> None:
        self.coverage_beta = coverage_beta
        self.reliability_beta = reliability_beta
        self.coverage_w = coverage_w
        self.accuracy_w = accuracy_w
        self.earliness_w = earliness_w
        self.reliability_w = reliability_w
        self.criticality_threshold = int(criticality_threshold)
        self.ws_start_of_descend = ws_start_of_descend
        self.normal_accuracy_floor = float(normal_accuracy_floor)
        self._evaluated_events: list[dict[str, Any]] = []

    @property
    def evaluated_events(self) -> pd.DataFrame:
        df = pd.DataFrame(self._evaluated_events)
        if not df.empty:
            df["anomaly_detected"] = df["max_criticality"] >= self.criticality_threshold
        return df

    @staticmethod
    def _create_ground_truth(
        event_start: pd.Timestamp | int,
        event_end: pd.Timestamp | int,
        normal_index: pd.Series,
        event_label: str,
    ) -> pd.Series:
        gt = pd.Series(data=~normal_index, index=normal_index.index, name="ground_truth").sort_index()
        if event_label == "anomaly":
            gt.loc[event_start:event_end] = True
        return gt

    def _calculate_weighted_score(self, event_prediction: pd.Series) -> float:
        """Calcula o Earliness Weighted Score (WS) exatamente como `CAREScore` do Fraunhofer IEE."""
        event_length = len(event_prediction)
        if event_length == 0:
            return 0.0
        numerator, denominator = self.ws_start_of_descend
        if denominator <= 0:
            raise ValueError("ws_start_of_descend denominator deve ser > 0")
        start_of_descend = numerator / denominator
        if not (0.0 <= start_of_descend < 1.0):
            raise ValueError("ws_start_of_descend deve satisfazer 0 <= num/den < 1")

        scale = int(denominator)
        scaled_len = event_length * scale
        cp = int(scaled_len * start_of_descend)

        x_values = np.linspace(0.0, float(scale), scaled_len)
        weights = np.zeros(scaled_len, dtype=float)
        weights[:cp] = float(scale)
        slope = 1.0 / (1.0 - start_of_descend)
        offset = float(scale) / (1.0 - start_of_descend)
        weights[cp:scaled_len] = offset - slope * x_values[cp:scaled_len]

        final_weights = weights[::scale] / float(scale)
        weight_sum = float(np.sum(final_weights))
        if weight_sum <= 0.0:
            return 0.0
        return float(np.sum(event_prediction.to_numpy(dtype=float) * final_weights) / weight_sum)

    def evaluate_event(
        self,
        event_start: pd.Timestamp | int,
        event_end: pd.Timestamp | int,
        event_label: str,
        predicted_anomalies: pd.Series,
        normal_index: pd.Series | None = None,
        event_id: int | None = None,
        ignore_normal_index: bool = False,
        subsystem_key: str = "",
    ) -> dict[str, Any]:
        """Avalia as predições binárias de um único evento do CARE to Compare."""
        if event_label not in ("anomaly", "normal"):
            raise ValueError(f"event_label inválido: {event_label!r}")

        preds = predicted_anomalies.sort_index().astype(bool)
        if normal_index is None or ignore_normal_index:
            norm_idx = pd.Series(True, index=preds.index, name="normal_index")
        else:
            norm_idx = normal_index.sort_index().reindex(preds.index, fill_value=True).astype(bool)

        gt = self._create_ground_truth(event_start, event_end, norm_idx, event_label)
        preds_in_event = preds.loc[event_start:event_end]
        if preds_in_event.empty:
            raise ValueError(
                f"Nenhum dado selecionado na janela [{event_start}, {event_end}] para event_id={event_id}."
            )

        ws_value = self._calculate_weighted_score(preds_in_event) if event_label == "anomaly" else float("nan")

        crit_series = calculate_criticality(
            anomalies=preds.loc[:event_end],
            normal_idx=norm_idx.loc[:event_end],
        )
        max_crit = int(crit_series.max()) if not crit_series.empty else 0

        first_detected: pd.Timestamp | int | None = None
        lead_time_days: float | None = None
        if event_label == "anomaly" and max_crit >= self.criticality_threshold:
            first_detected = crit_series[crit_series >= self.criticality_threshold].index[0]
            if isinstance(event_end, pd.Timestamp) and isinstance(first_detected, pd.Timestamp):
                lead_time_days = float((event_end - first_detected).total_seconds() / 86400.0)

        y_true = gt[norm_idx].to_numpy(dtype=bool)
        y_pred = preds[norm_idx].to_numpy(dtype=bool)

        f_beta = (
            float(fbeta_score(y_true=y_true, y_pred=y_pred, beta=self.coverage_beta, zero_division=0.0))
            if event_label == "anomaly"
            else float("nan")
        )
        acc = float(accuracy_score(y_true=y_true, y_pred=y_pred))
        tn, fp, fn, tp = confusion_matrix(y_true=y_true, y_pred=y_pred, labels=[False, True]).ravel()

        record: dict[str, Any] = {
            "event_id": int(event_id) if event_id is not None else len(self._evaluated_events),
            "event_label": event_label,
            "subsystem_key": subsystem_key,
            "weighted_score": ws_value,
            "max_criticality": max_crit,
            "anomaly_detected": max_crit >= self.criticality_threshold,
            "first_detected": str(first_detected) if first_detected is not None else None,
            "lead_time_days": round(lead_time_days, 3) if lead_time_days is not None else None,
            "f_beta_score": f_beta,
            "accuracy": acc,
            "tp": int(tp),
            "fp": int(fp),
            "tn": int(tn),
            "fn": int(fn),
        }
        self._evaluated_events.append(record)
        return record

    def summarize(self, wind_farm: str = "A") -> CareBenchmarkSummary:
        """Consolida o CARE Score oficial com as regras de penalidade da Eq. 5."""
        df = self.evaluated_events
        if df.empty or df["event_label"].nunique() < 2:
            raise ValueError("CARE Score exige ao menos 1 evento 'anomaly' e 1 evento 'normal'.")

        is_anom = df["event_label"] == "anomaly"
        avg_coverage = float(df.loc[is_anom, "f_beta_score"].mean())
        avg_earliness = float(df.loc[is_anom, "weighted_score"].mean())
        avg_accuracy = float(df.loc[~is_anom, "accuracy"].mean())
        reliability = float(
            fbeta_score(
                y_true=is_anom.to_numpy(dtype=bool),
                y_pred=df["anomaly_detected"].to_numpy(dtype=bool),
                beta=self.reliability_beta,
                zero_division=0.0,
            )
        )

        if int(df["anomaly_detected"].sum()) == 0:
            care_final = 0.0
        elif avg_accuracy <= self.normal_accuracy_floor:
            care_final = avg_accuracy
        else:
            w_sum = self.coverage_w + self.earliness_w + self.reliability_w + self.accuracy_w
            care_final = (
                self.coverage_w * avg_coverage
                + self.earliness_w * avg_earliness
                + self.reliability_w * reliability
                + self.accuracy_w * avg_accuracy
            ) / w_sum

        valid_leads = df.loc[is_anom & df["lead_time_days"].notna(), "lead_time_days"]
        median_lead = float(valid_leads.median()) if not valid_leads.empty else None

        return CareBenchmarkSummary(
            wind_farm=wind_farm,
            evaluated_events=len(df),
            anomaly_events=int(is_anom.sum()),
            normal_events=int((~is_anom).sum()),
            coverage=round(avg_coverage, 4),
            accuracy=round(avg_accuracy, 4),
            reliability=round(reliability, 4),
            earliness=round(avg_earliness, 4),
            care_score=round(float(care_final), 4),
            median_lead_time_days=round(median_lead, 2) if median_lead is not None else None,
        )
