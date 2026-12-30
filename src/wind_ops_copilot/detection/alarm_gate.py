"""Máquina de estados operacional Criticality + Gate ISA-18.2 (Camada 2B).

Combina o contador discreto oficial de Criticidade (Algoritmo 1 de Gück et al., 2024)
com controle de fadiga de alarmes inspirado na norma ISA-18.2:
- `NORMAL` -> `PRE_WARNING` quando `criticality >= 36` (6 h acumuladas)
- `PRE_WARNING` -> `CONFIRMED_ALARM` quando `criticality >= 72` (12 h acumuladas)
- Histerese de retorno a `NORMAL` somente quando `criticality < 24`
- Cooldown de `36` intervalos (`6 h`) sem re-acionar o Agente LLM no mesmo episódio
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from wind_ops_copilot.registry import WindOpsRegistry
from wind_ops_copilot.schemas import AlarmState


@dataclass(frozen=True)
class AlarmStepDecision:
    """Decisão causal emitida pelo Gate ISA-18.2 a cada passo de 10 minutos."""

    criticality: int
    alarm_state: AlarmState
    alarm_just_confirmed: bool
    in_cooldown: bool


class ISA182AlarmGate:
    """Gate causal anti-fadiga acoplado ao contador oficial de Criticality."""

    def __init__(
        self,
        pre_warning_criticality: int = 36,
        confirmed_alarm_criticality: int = 72,
        clear_hysteresis_criticality: int = 24,
        cooldown_steps: int = 36,
    ) -> None:
        if not (0 <= clear_hysteresis_criticality < pre_warning_criticality <= confirmed_alarm_criticality):
            raise ValueError(
                "Limiares devem satisfazer 0 <= clear_hysteresis < pre_warning <= confirmed_alarm."
            )
        self.pre_warning_criticality = int(pre_warning_criticality)
        self.confirmed_alarm_criticality = int(confirmed_alarm_criticality)
        self.clear_hysteresis_criticality = int(clear_hysteresis_criticality)
        self.cooldown_steps = int(cooldown_steps)

        self.criticality: int = 0
        self.state: AlarmState = "NORMAL"
        self.cooldown_remaining: int = 0

    @classmethod
    def from_registry(cls, registry: WindOpsRegistry) -> ISA182AlarmGate:
        cfg = registry.alarm_gate
        return cls(
            pre_warning_criticality=int(cfg.get("pre_warning_criticality", 36)),
            confirmed_alarm_criticality=int(cfg.get("confirmed_alarm_criticality", 72)),
            clear_hysteresis_criticality=int(cfg.get("clear_hysteresis_criticality", 24)),
            cooldown_steps=int(cfg.get("cooldown_steps", 36)),
        )

    def reset(self) -> None:
        self.criticality = 0
        self.state = "NORMAL"
        self.cooldown_remaining = 0

    def update(self, is_point_anomaly: bool, is_normal_operation: bool = True) -> AlarmStepDecision:
        """Processa um único timestamp de 10 min sem look-ahead."""
        # Algoritmo 1 (Gück et al., 2024): atualiza criticidade apenas em operação normal
        if is_normal_operation:
            if is_point_anomaly:
                self.criticality += 1
            else:
                self.criticality = max(0, self.criticality - 1)

        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

        prev_state = self.state
        if self.state == "NORMAL":
            if self.criticality >= self.confirmed_alarm_criticality:
                self.state = "CONFIRMED_ALARM"
            elif self.criticality >= self.pre_warning_criticality:
                self.state = "PRE_WARNING"
        elif self.state == "PRE_WARNING":
            if self.criticality >= self.confirmed_alarm_criticality:
                self.state = "CONFIRMED_ALARM"
            elif self.criticality < self.clear_hysteresis_criticality:
                self.state = "NORMAL"
        elif self.state == "CONFIRMED_ALARM" and self.criticality < self.clear_hysteresis_criticality:
            self.state = "NORMAL"

        just_confirmed = (
            self.state == "CONFIRMED_ALARM"
            and prev_state != "CONFIRMED_ALARM"
            and self.cooldown_remaining == 0
        )
        if just_confirmed:
            self.cooldown_remaining = self.cooldown_steps

        return AlarmStepDecision(
            criticality=self.criticality,
            alarm_state=self.state,
            alarm_just_confirmed=just_confirmed,
            in_cooldown=self.cooldown_remaining > 0,
        )

    def evaluate_series(
        self,
        anomalies: pd.Series,
        normal_idx: pd.Series | None = None,
    ) -> pd.DataFrame:
        """Avalia uma série completa de flags binárias reiniciando o estado interno."""
        self.reset()
        anom_arr = anomalies.to_numpy(dtype=bool)
        if normal_idx is None:
            norm_arr = [True] * len(anom_arr)
        else:
            norm_arr = normal_idx.reindex(anomalies.index, fill_value=True).to_numpy(dtype=bool)

        rows = []
        for is_anom, is_norm in zip(anom_arr, norm_arr, strict=True):
            dec = self.update(bool(is_anom), bool(is_norm))
            rows.append(
                {
                    "criticality": dec.criticality,
                    "alarm_state": dec.alarm_state,
                    "alarm_just_confirmed": dec.alarm_just_confirmed,
                    "in_cooldown": dec.in_cooldown,
                }
            )
        return pd.DataFrame(rows, index=anomalies.index)
