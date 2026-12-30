"""Executa o benchmark oficial CARE Score nos eventos reais de qualquer parque (A, B ou C — CARE v6).

Compara 3 famílias NBM sob o mesmo split cronológico anti-leakage (80% fit / 20% calibração):
- AutoencoderNBM (Mahalanobis regularizada)
- AutoencoderNBM (RMSE)
- ConformalPCANBM (Liu et al., 2026)
- IsolationForestNBM (Gück et al., 2024 calibrado)

Salva o relatório auditável em `models/care_benchmark_wf<a|b|c>.json`.
"""

from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from wind_ops_copilot.detection import (
    AutoencoderNBM,
    CAREScorer,
    ConformalPCANBM,
    IsolationForestNBM,
)
from wind_ops_copilot.registry import DEFAULT_REGISTRY_PATH, load_registry
from wind_ops_copilot.replay import (
    ScadaPreprocessor,
    load_event_catalog,
    load_event_chronological_split,
)

PROJECT_ROOT = DEFAULT_REGISTRY_PATH.parents[1]


def run_benchmark(wind_farm: str = "A", alpha: float = 0.03, max_epochs: int = 30) -> dict:
    fid = wind_farm.strip().upper()
    reg = load_registry()
    farm_spec = reg.wind_farms[fid]
    catalog = load_event_catalog(wind_farm=fid, registry=reg)

    scorers = {
        "autoencoder_mahalanobis": CAREScorer(criticality_threshold=72),
        "autoencoder_rmse": CAREScorer(criticality_threshold=72),
        "conformal_pca": CAREScorer(criticality_threshold=72),
        "isolation_forest": CAREScorer(criticality_threshold=72),
    }
    timings: dict[str, float] = {k: 0.0 for k in scorers}

    print(
        f"==> Avaliando {len(catalog)} eventos reais do Wind Farm {fid} "
        f"(CARE v6, alpha={alpha}, ignore_normal_index={farm_spec.ignore_normal_index_in_eval})..."
    )
    for idx, ev in enumerate(catalog, start=1):
        split = load_event_chronological_split(
            event_id=ev.event_id,
            wind_farm=fid,
            registry=reg,
            fit_ratio=0.80,
            max_fit_rows=18000,
            max_calibration_rows=6000,
        )
        prep = ScadaPreprocessor(
            farm_spec=split.farm_spec,
            sensor_columns=split.sensor_columns,
        ).fit(split.fit_df)

        x_fit = prep.transform(split.fit_df).to_numpy(dtype=float)
        x_cal = prep.transform(split.calibration_df).to_numpy(dtype=float)
        x_pred = prep.transform(split.prediction_df).to_numpy(dtype=float)
        pred_index = pd.DatetimeIndex(split.prediction_df["time_stamp"])
        norm_idx = pd.Series(split.prediction_normal_mask.to_numpy(dtype=bool), index=pred_index)

        models = {
            "autoencoder_mahalanobis": AutoencoderNBM(
                alpha=alpha, score_metric="mahalanobis", max_epochs=max_epochs, random_state=42
            ),
            "autoencoder_rmse": AutoencoderNBM(
                alpha=alpha, score_metric="rmse", max_epochs=max_epochs, random_state=42
            ),
            "conformal_pca": ConformalPCANBM(alpha=alpha),
            "isolation_forest": IsolationForestNBM(alpha=alpha, random_state=42),
        }

        for name, model in models.items():
            t0 = time.perf_counter()
            model.fit(x_fit, x_cal)
            preds_bool = pd.Series(model.predict_anomalies(x_pred), index=pred_index)
            timings[name] += time.perf_counter() - t0
            scorers[name].evaluate_event(
                event_start=ev.event_start,
                event_end=ev.event_end,
                event_label=ev.event_label,
                predicted_anomalies=preds_bool,
                normal_index=norm_idx,
                event_id=ev.event_id,
                ignore_normal_index=farm_spec.ignore_normal_index_in_eval,
                subsystem_key=ev.subsystem_key,
            )

        print(f"  [{idx:02d}/{len(catalog)}] event_id={ev.event_id:2d} ({ev.subsystem_key:<17s} | {ev.event_label})")

    report: dict = {
        "dataset": f"{reg.dataset_name} v{reg.dataset_version} (Zenodo {reg.zenodo_record_id})",
        "wind_farm": fid,
        "alpha": alpha,
        "criticality_threshold": 72,
        "ignore_normal_index_in_eval": farm_spec.ignore_normal_index_in_eval,
        "models": {},
    }

    print(f"\n=== RESULTADO CONSOLIDADO — WIND FARM {fid} ({len(catalog)} EVENTOS) ===")
    for name, scorer in scorers.items():
        summary = scorer.summarize(wind_farm=fid)
        ev_df = scorer.evaluated_events
        detected_anom = int(ev_df.loc[ev_df["event_label"] == "anomaly", "anomaly_detected"].sum())
        false_alarm_norm = int(ev_df.loc[ev_df["event_label"] == "normal", "anomaly_detected"].sum())
        report["models"][name] = {
            "summary": summary.model_dump(),
            "detected_anomalies": f"{detected_anom}/{summary.anomaly_events}",
            "false_alarm_events": f"{false_alarm_norm}/{summary.normal_events}",
            "total_runtime_seconds": round(timings[name], 2),
            "per_event": ev_df.to_dict(orient="records"),
        }
        print(
            f"  {name:<24s} | CARE={summary.care_score:.4f} | "
            f"C={summary.coverage:.3f} A={summary.accuracy:.3f} R={summary.reliability:.3f} E={summary.earliness:.3f} | "
            f"Det={detected_anom}/{summary.anomaly_events} FP_ev={false_alarm_norm}/{summary.normal_events} | "
            f"Lead={summary.median_lead_time_days}d | {timings[name]:.1f}s"
        )

    out_path = PROJECT_ROOT / "models" / f"care_benchmark_wf{fid.lower()}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nRelatório salvo em: {out_path}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark oficial CARE Score (Wind Farms A, B ou C)")
    parser.add_argument("--wind-farm", default="A", choices=["A", "B", "C"], help="Parque eólico a avaliar")
    parser.add_argument("--alpha", type=float, default=0.03, help="Nível split-conformal (default 0.03)")
    parser.add_argument("--max-epochs", type=int, default=30, help="Épocas máximas do AutoencoderNBM")
    args = parser.parse_args()
    run_benchmark(wind_farm=args.wind_farm, alpha=args.alpha, max_epochs=args.max_epochs)


if __name__ == "__main__":
    main()
