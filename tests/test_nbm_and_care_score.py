"""Testes unitários e de rigor matemático do Marco M2 (CARE Score, Criticality e NBM)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from wind_ops_copilot.detection import (
    AutoencoderNBM,
    CAREScorer,
    ConformalPCANBM,
    IsolationForestNBM,
    calculate_criticality,
)
from wind_ops_copilot.registry import load_registry
from wind_ops_copilot.replay import ScadaPreprocessor, load_event_chronological_split


def test_calculate_criticality_matches_algorithm_1() -> None:
    idx = pd.date_range("2023-01-01", periods=8, freq="10min")
    anomalies = pd.Series([True, True, True, False, True, True, False, False], index=idx)
    # Posição 2 não-normal (mantém valor), posição 3 normal+sem anomalia (decresce -1)
    normal_idx = pd.Series([True, True, False, True, True, True, True, True], index=idx)

    crit = calculate_criticality(anomalies, normal_idx=normal_idx)
    assert list(crit.values) == [1, 2, 2, 1, 2, 3, 2, 1]


def test_care_scorer_exact_weights_and_penalty_rules() -> None:
    idx = pd.date_range("2023-01-01", periods=100, freq="10min")

    # 1. Caso perfeito: 100% anomalia detectada no intervalo [20..99], 0 falsos alarmes no normal
    scorer = CAREScorer(criticality_threshold=72)
    pred_anom = pd.Series([False] * 20 + [True] * 80, index=idx)
    pred_norm = pd.Series([False] * 100, index=idx)
    scorer.evaluate_event(idx[20], idx[99], "anomaly", pred_anom, event_id=1, ignore_normal_index=True)
    scorer.evaluate_event(idx[0], idx[99], "normal", pred_norm, event_id=2, ignore_normal_index=True)
    summary = scorer.summarize(wind_farm="A")
    assert summary.coverage == 1.0
    assert summary.accuracy == 1.0
    assert summary.reliability == 1.0
    assert summary.earliness == 1.0
    assert summary.care_score == 1.0

    # 2. Penalidade: zero anomalias detectadas -> CARE == 0.0
    scorer_zero = CAREScorer(criticality_threshold=72)
    scorer_zero.evaluate_event(idx[20], idx[99], "anomaly", pred_norm, event_id=1, ignore_normal_index=True)
    scorer_zero.evaluate_event(idx[0], idx[99], "normal", pred_norm, event_id=2, ignore_normal_index=True)
    assert scorer_zero.summarize(wind_farm="A").care_score == 0.0

    # 3. Penalidade: Accuracy normal <= 0.50 -> CARE == Accuracy
    scorer_fp = CAREScorer(criticality_threshold=72)
    bad_norm = pd.Series([True] * 80 + [False] * 20, index=idx)  # Accuracy = 0.20
    scorer_fp.evaluate_event(idx[20], idx[99], "anomaly", pred_anom, event_id=1, ignore_normal_index=True)
    scorer_fp.evaluate_event(idx[0], idx[99], "normal", bad_norm, event_id=2, ignore_normal_index=True)
    res_fp = scorer_fp.summarize(wind_farm="A")
    assert abs(res_fp.accuracy - 0.20) < 1e-6
    assert abs(res_fp.care_score - 0.20) < 1e-6

    # 4. Verifica peso dobrado em Accuracy: (C + E + R + 2*A) / 5
    scorer_w = CAREScorer(criticality_threshold=72)
    partial_norm = pd.Series([True] * 20 + [False] * 80, index=idx)  # Accuracy = 0.80, max_crit = 20 < 72
    scorer_w.evaluate_event(idx[20], idx[99], "anomaly", pred_anom, event_id=1, ignore_normal_index=True)
    scorer_w.evaluate_event(idx[0], idx[99], "normal", partial_norm, event_id=2, ignore_normal_index=True)
    res_w = scorer_w.summarize(wind_farm="A")
    expected = (res_w.coverage + res_w.earliness + res_w.reliability + 2.0 * res_w.accuracy) / 5.0
    assert abs(res_w.care_score - round(expected, 4)) < 1e-4


def test_autoencoder_analytical_input_gradient_matches_finite_differences() -> None:
    rng = np.random.default_rng(7)
    x_fit = rng.normal(size=(200, 10))
    x_cal = rng.normal(size=(50, 10))
    ae = AutoencoderNBM(hidden_dim=12, latent_dim=4, max_epochs=5, random_state=7).fit(x_fit, x_cal)

    x_probe = rng.normal(size=(3, 10))
    _, grad_analytic = ae.forward_and_input_grad(x_probe)

    eps = 1e-6
    grad_num = np.zeros_like(x_probe)
    for i in range(x_probe.shape[0]):
        for j in range(x_probe.shape[1]):
            xp = x_probe.copy()
            xm = x_probe.copy()
            xp[i, j] += eps
            xm[i, j] -= eps
            lp = 0.5 * float(np.mean((ae.reconstruct(xp) - xp) ** 2))
            lm = 0.5 * float(np.mean((ae.reconstruct(xm) - xm) ** 2))
            grad_num[i, j] = (lp - lm) / (2.0 * eps)

    max_err = float(np.max(np.abs(grad_analytic - grad_num)))
    assert max_err < 1e-5, f"Gradiente analítico divergiu das diferenças finitas: {max_err}"


def test_nbm_models_end_to_end_on_ci_samples() -> None:
    reg = load_registry()
    scorer = CAREScorer(criticality_threshold=36)

    for event_id in (72, 25):
        split = load_event_chronological_split(
            event_id=event_id,
            wind_farm="A",
            registry=reg,
            prefer_samples=True,
        )
        prep = ScadaPreprocessor(split.farm_spec, split.sensor_columns).fit(split.fit_df)
        xf = prep.transform(split.fit_df).to_numpy(dtype=float)
        xc = prep.transform(split.calibration_df).to_numpy(dtype=float)
        xp = prep.transform(split.prediction_df).to_numpy(dtype=float)
        idx = pd.DatetimeIndex(split.prediction_df["time_stamp"])

        ae = AutoencoderNBM(alpha=0.05, max_epochs=8, random_state=42).fit(xf, xc)
        pca = ConformalPCANBM(alpha=0.05).fit(xf, xc)
        iso = IsolationForestNBM(alpha=0.05, n_estimators=25, random_state=42).fit(xf, xc)

        for model in (ae, pca, iso):
            scores = model.score(xp)
            assert scores.shape == (len(xp),)
            assert np.all(np.isfinite(scores))

        preds = pd.Series(ae.predict_anomalies(xp), index=idx)
        scorer.evaluate_event(
            event_start=split.meta.event_start,
            event_end=split.meta.event_end,
            event_label=split.meta.event_label,
            predicted_anomalies=preds,
            event_id=event_id,
            ignore_normal_index=True,
        )

    summary = scorer.summarize(wind_farm="A")
    assert 0.0 <= summary.care_score <= 1.0
    assert summary.evaluated_events == 2
