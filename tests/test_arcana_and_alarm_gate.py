"""Testes do Marco M3: Causa Raiz ARCANA e Máquina de Estados Criticality / ISA-18.2."""

from __future__ import annotations

import numpy as np
import pandas as pd

from wind_ops_copilot.detection import (
    ArcanaExplainer,
    AutoencoderNBM,
    ISA182AlarmGate,
    calculate_criticality,
)
from wind_ops_copilot.registry import load_registry
from wind_ops_copilot.replay import ScadaPreprocessor, load_event_chronological_split


def test_arcana_isolates_injected_fault_without_smearing() -> None:
    """Falha injetada em 1 sensor altamente correlacionado deve ser isolada pelo ARCANA melhor que RE bruto."""
    rng = np.random.default_rng(7)
    n_fit, n_cal, n_anom, d = 900, 200, 24, 12

    # 3 fatores latentes físicos fortemente acoplados em 12 sensores (simula correlação SCADA)
    mixing = rng.normal(0.0, 1.0, size=(3, d))
    z_fit = rng.normal(0.0, 1.0, size=(n_fit, 3))
    z_cal = rng.normal(0.0, 1.0, size=(n_cal, 3))
    z_anom = rng.normal(0.0, 1.0, size=(n_anom, 3))

    x_fit = z_fit @ mixing + rng.normal(0.0, 0.05, size=(n_fit, d))
    x_cal = z_cal @ mixing + rng.normal(0.0, 0.05, size=(n_cal, d))
    x_anom = z_anom @ mixing + rng.normal(0.0, 0.05, size=(n_anom, d))

    # Padroniza usando somente fit
    mu = x_fit.mean(axis=0)
    sd = x_fit.std(axis=0)
    x_fit_s = (x_fit - mu) / sd
    x_cal_s = (x_cal - mu) / sd
    x_anom_s = (x_anom - mu) / sd

    fault_idx = 2
    x_anom_s[:, fault_idx] += 5.0

    ae = AutoencoderNBM(
        hidden_dim=16,
        latent_dim=4,
        max_epochs=40,
        patience=8,
        batch_size=64,
        random_state=7,
    ).fit(x_fit_s, x_cal_s)

    explainer = ArcanaExplainer(ae, alpha=0.80, num_iter=250)
    x_bias, losses = explainer.optimize_bias(x_anom_s)

    names = [f"s_{i}" for i in range(d)]
    arcana_imp = explainer.aggregate_importances(x_bias, names)
    raw_imp = explainer.raw_error_importances(x_anom_s, names)

    top_arcana_sensor = max(arcana_imp, key=lambda k: arcana_imp[k])
    assert top_arcana_sensor == f"s_{fault_idx}"
    # ARCANA deve concentrar muito mais massa no sensor causador do que o erro bruto (menos smearing)
    assert arcana_imp[f"s_{fault_idx}"] > raw_imp[f"s_{fault_idx}"]
    assert arcana_imp[f"s_{fault_idx}"] >= 0.45

    # Entrada corrigida x + x_bias deve reduzir drasticamente o erro de reconstrução
    mse_before = float(np.mean((ae.reconstruct(x_anom_s) - x_anom_s) ** 2))
    mse_after = float(np.mean((ae.reconstruct(x_anom_s + x_bias) - (x_anom_s + x_bias)) ** 2))
    assert mse_after < mse_before * 0.25
    assert losses["loss_total"] >= 0.0


def test_arcana_maps_all_four_wfa_subsystems_on_ci_samples() -> None:
    """ARCANA aponta o sensor físico primário e infere o subsistema RDS-PP nos 4 tipos de falha do WF-A."""
    reg = load_registry()

    # (event_id, expected_subsystem, primary_physical_sensor)
    cases = [
        (72, "GEARBOX", "sensor_11_avg"),
        (0, "GENERATOR_BEARING", "sensor_13_avg"),
        (22, "HYDRAULIC_GROUP", "sensor_41_avg"),
        (68, "TRANSFORMER", "sensor_39_avg"),
    ]

    for event_id, expected_sub, primary_sensor in cases:
        bundle = load_event_chronological_split(event_id, wind_farm="A", prefer_samples=True)
        prep = ScadaPreprocessor(bundle.farm_spec, bundle.sensor_columns).fit(bundle.fit_df)
        x_fit = prep.transform(bundle.fit_df).to_numpy()
        x_cal = prep.transform(bundle.calibration_df).to_numpy()

        ae = AutoencoderNBM(
            hidden_dim=32,
            latent_dim=12,
            max_epochs=18,
            patience=5,
            batch_size=64,
            score_metric="rmse",
            random_state=42,
        ).fit(x_fit, x_cal)

        # Injeta deriva física controlada de +6σ no sensor primário sobre janela normal real
        raw_win = bundle.calibration_df.tail(24).copy()
        assert primary_sensor in prep.feature_names_out_
        sensor_std = float(prep.stds_[primary_sensor])  # type: ignore[index]
        raw_win[primary_sensor] = raw_win[primary_sensor] + np.linspace(3.0, 6.0, len(raw_win)) * sensor_std
        x_fault = prep.transform(raw_win).to_numpy()

        explainer = ArcanaExplainer(ae, alpha=0.80, num_iter=250)
        attributions, inferred_sub, raw_imp = explainer.explain_window(
            x_scaled=x_fault,
            preprocessor=prep,
            raw_window_df=raw_win,
            feature_descriptions=bundle.feature_descriptions,
            registry=reg,
            top_k=5,
        )

        assert len(attributions) == 5
        top_names = [a.sensor_name for a in attributions[:2]]
        assert primary_sensor in top_names, f"Evento {event_id}: esperado {primary_sensor} em {top_names}"
        assert inferred_sub == expected_sub, f"Evento {event_id}: inferido {inferred_sub} != {expected_sub}"

        primary_attr = next(a for a in attributions if a.sensor_name == primary_sensor)
        assert primary_attr.arcana_importance > raw_imp[primary_sensor]
        assert primary_attr.observed_value is not None
        assert primary_attr.expected_normal_value is not None
        assert primary_attr.thermal_delta_vs_ambient is not None
        assert primary_attr.trend_per_day is not None and primary_attr.trend_per_day > 0.0


def test_alarm_gate_matches_official_criticality_and_enforces_isa182() -> None:
    """Gate ISA-18.2 reproduz Algoritmo 1, suprime ruído curto e aplica histerese + cooldown."""
    reg = load_registry()
    gate = ISA182AlarmGate.from_registry(reg)

    # 1) Pico isolado de 20 passos (3h20) -> nunca dispara PRE_WARNING (36) nem CONFIRMED_ALARM (72)
    noise = pd.Series([True] * 20 + [False] * 30)
    df_noise = gate.evaluate_series(noise)
    assert (df_noise["alarm_state"] == "NORMAL").all()
    assert not df_noise["alarm_just_confirmed"].any()

    # 2) Degradação sustentada + pausa não-normal + queda parcial (histerese) + retomada (cooldown)
    # 80 anomalias -> crit=80 (PRE_WARNING em 36, CONFIRMED em 72, dispara 1x)
    # 10 passos com normal_idx=False -> crit permanece congelado em 80
    # 50 passos normais sem anomalia -> crit cai de 80 para 30 (>= 24 -> mantém CONFIRMED por histerese!)
    # 10 passos normais sem anomalia -> crit cai de 30 para 20 (< 24 -> limpa para NORMAL)
    anoms = pd.Series([True] * 80 + [False] * 10 + [False] * 50 + [False] * 10)
    norm_idx = pd.Series([True] * 80 + [False] * 10 + [True] * 60)

    df = gate.evaluate_series(anoms, normal_idx=norm_idx)
    official_crit = calculate_criticality(anoms, normal_idx=norm_idx)
    assert (df["criticality"] == official_crit).all()

    assert df.loc[34, "alarm_state"] == "NORMAL"
    assert df.loc[35, "alarm_state"] == "PRE_WARNING"
    assert df.loc[71, "alarm_state"] == "CONFIRMED_ALARM"
    assert int(df["alarm_just_confirmed"].sum()) == 1
    assert bool(df.loc[71, "alarm_just_confirmed"]) is True

    # Durante normal_idx=False (80..89), criticidade congela em 80
    assert (df.loc[80:89, "criticality"] == 80).all()

    # Em crit=30 (índice 139, ainda >= 24), histerese mantém CONFIRMED_ALARM
    assert int(df.loc[139, "criticality"]) == 30
    assert df.loc[139, "alarm_state"] == "CONFIRMED_ALARM"

    # Em crit=23 (índice 146, < 24), retorna a NORMAL
    assert int(df.loc[146, "criticality"]) == 23
    assert df.loc[146, "alarm_state"] == "NORMAL"

    # 3) Teste explícito de cooldown: se limpar e re-confirmar dentro de cooldown_steps, não re-aciona LLM
    fast_gate = ISA182AlarmGate(
        pre_warning_criticality=2,
        confirmed_alarm_criticality=4,
        clear_hysteresis_criticality=1,
        cooldown_steps=15,
    )
    # 4 True (confirma t=3, cooldown=15), 4 False (crit=0, limpa t=7), 4 True (re-confirma t=11 ainda em cooldown!)
    seq = pd.Series([True] * 4 + [False] * 4 + [True] * 4)
    df_cd = fast_gate.evaluate_series(seq)
    assert bool(df_cd.loc[3, "alarm_just_confirmed"]) is True
    assert df_cd.loc[11, "alarm_state"] == "CONFIRMED_ALARM"
    assert bool(df_cd.loc[11, "alarm_just_confirmed"]) is False
