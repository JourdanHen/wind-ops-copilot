"""Modelos de Comportamento Normal (NBM) para detecção precoce em SCADA eólico (Camada 2A).

Implementa 3 famílias sob o mesmo protocolo cronológico anti-leakage (`fit` / `calibration` disjunto):
1. `AutoencoderNBM` (Primário): Autoencoder *undercomplete* simétrico em NumPy BLAS (Adam +
   early stopping + distância de Mahalanobis regularizada / RMSE + gradiente analítico exato
   pronto para o algoritmo ARCANA no M3).
2. `ConformalPCANBM` (Baseline 1 — Liu et al., 2026): PCA (99% variância) + erro de reconstrução.
3. `IsolationForestNBM` (Baseline 2 — Gück et al., 2024): PCA (99%) + Isolation Forest calibrado.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest


def split_conformal_threshold(calibration_scores: np.ndarray, alpha: float) -> float:
    """Calcula limiar split-conformal finito-amostral `q_alpha = s_(ceil((n+1)(1-alpha)))`."""
    scores = np.sort(np.asarray(calibration_scores, dtype=float))
    n = len(scores)
    if n == 0:
        raise ValueError("Bloco de calibração vazio.")
    rank = int(np.ceil((n + 1) * (1.0 - alpha)))
    idx = min(n - 1, max(0, rank - 1))
    return float(scores[idx])


def _silu(z: np.ndarray) -> np.ndarray:
    sig = 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))
    return z * sig


def _silu_grad(z: np.ndarray) -> np.ndarray:
    sig = 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))
    return sig * (1.0 + z * (1.0 - sig))


class AutoencoderNBM:
    """Autoencoder *undercomplete* (D -> H -> L -> H -> D) em NumPy BLAS com gradiente analítico.

    Vantagens de engenharia (Ponytail):
    - Zero dependência pesada de TensorFlow/PyTorch (~2 GB) no runtime e CI.
    - Treina em ~1–2 s por evento (~40k x 56) em CPU usando BLAS nativo.
    - Expõe `forward_and_input_grad(x)` com gradiente analítico exato da reconstrução em relação
      à entrada `x` para execução ultrarrápida do ARCANA (Roelofs et al., 2021) no M3.
    """

    def __init__(
        self,
        hidden_dim: int = 48,
        latent_dim: int = 16,
        alpha: float = 0.02,
        lr: float = 2e-3,
        weight_decay: float = 1e-4,
        batch_size: int = 256,
        max_epochs: int = 35,
        patience: int = 5,
        score_metric: str = "mahalanobis",
        mahalanobis_shrinkage: float = 0.10,
        random_state: int = 42,
    ) -> None:
        self.hidden_dim = int(hidden_dim)
        self.latent_dim = int(latent_dim)
        self.alpha = float(alpha)
        self.lr = float(lr)
        self.weight_decay = float(weight_decay)
        self.batch_size = int(batch_size)
        self.max_epochs = int(max_epochs)
        self.patience = int(patience)
        self.score_metric = score_metric
        self.mahalanobis_shrinkage = float(mahalanobis_shrinkage)
        self.random_state = int(random_state)

        self.weights_: list[np.ndarray] = []
        self.biases_: list[np.ndarray] = []
        self.err_mean_: np.ndarray | None = None
        self.inv_cov_: np.ndarray | None = None
        self.threshold_: float = 0.0
        self.best_cal_mse_: float = float("inf")

    def _init_params(self, input_dim: int) -> None:
        rng = np.random.default_rng(self.random_state)
        h = min(self.hidden_dim, max(16, input_dim))
        lat = min(self.latent_dim, max(4, h // 2))
        dims = [input_dim, h, lat, h, input_dim]
        self.weights_ = [
            rng.normal(0.0, np.sqrt(2.0 / (dims[i] + dims[i + 1])), size=(dims[i], dims[i + 1]))
            for i in range(4)
        ]
        self.biases_ = [np.zeros(dims[i + 1], dtype=float) for i in range(4)]

    def _forward_cache(self, x: np.ndarray) -> tuple[np.ndarray, list[np.ndarray], list[np.ndarray]]:
        a = x
        activations = [a]
        pre_acts: list[np.ndarray] = []
        for idx in range(4):
            z = a @ self.weights_[idx] + self.biases_[idx]
            pre_acts.append(z)
            a = _silu(z) if idx < 3 else z
            activations.append(a)
        return a, activations, pre_acts

    def reconstruct(self, x: np.ndarray) -> np.ndarray:
        x_arr = np.asarray(x, dtype=float)
        x_hat, _, _ = self._forward_cache(x_arr)
        return x_hat

    def forward_and_input_grad(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Retorna `(x_hat, dL_dx)` para `L = 0.5 * mean((x_hat - x)^2)` — base exata do ARCANA."""
        x_arr = np.asarray(x, dtype=float)
        x_hat, _, pre_acts = self._forward_cache(x_arr)
        n_elem = float(x_arr.size)
        diff = (x_hat - x_arr) / n_elem  # dL / d(x_hat)
        # Backprop através do decoder e encoder até x
        delta = diff
        for idx in (3, 2, 1, 0):
            if idx < 3:
                delta = delta * _silu_grad(pre_acts[idx])
            delta = delta @ self.weights_[idx].T
        # Regra da cadeia total: d(0.5*(AE(x)-x)^2)/dx = J_AE^T (AE(x)-x) - (AE(x)-x)
        return x_hat, delta - diff

    def _fit_error_metric(self, residuals_fit: np.ndarray) -> None:
        self.err_mean_ = residuals_fit.mean(axis=0)
        centered = residuals_fit - self.err_mean_
        cov = (centered.T @ centered) / max(1, len(centered) - 1)
        diag_var = np.diag(np.diag(cov))
        # Regularização Ledoit-Wolf simplificada (estável mesmo em sensores colineares)
        lam = self.mahalanobis_shrinkage
        reg_cov = (1.0 - lam) * cov + lam * diag_var + 1e-3 * np.eye(cov.shape[0])
        self.inv_cov_ = np.linalg.pinv(reg_cov)

    def fit(self, x_fit: np.ndarray, x_cal: np.ndarray) -> AutoencoderNBM:
        """Treina o Autoencoder em `x_fit` com early stopping e calibra limiar em `x_cal`."""
        xf = np.asarray(x_fit, dtype=float)
        xc = np.asarray(x_cal, dtype=float)
        n_samples, input_dim = xf.shape
        self._init_params(input_dim)

        rng = np.random.default_rng(self.random_state)
        m_w = [np.zeros_like(w) for w in self.weights_]
        v_w = [np.zeros_like(w) for w in self.weights_]
        m_b = [np.zeros_like(b) for b in self.biases_]
        v_b = [np.zeros_like(b) for b in self.biases_]
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        step = 0

        best_weights = [w.copy() for w in self.weights_]
        best_biases = [b.copy() for b in self.biases_]
        best_cal_loss = float("inf")
        stale_epochs = 0

        for _epoch in range(self.max_epochs):
            perm = rng.permutation(n_samples)
            for start in range(0, n_samples, self.batch_size):
                batch_idx = perm[start : start + self.batch_size]
                xb = xf[batch_idx]
                x_hat, acts, pre_acts = self._forward_cache(xb)

                step += 1
                delta = (2.0 / float(xb.size)) * (x_hat - xb)
                bc1 = 1.0 - beta1**step
                bc2 = 1.0 - beta2**step

                for idx in (3, 2, 1, 0):
                    if idx < 3:
                        delta = delta * _silu_grad(pre_acts[idx])
                    gw = acts[idx].T @ delta + self.weight_decay * self.weights_[idx]
                    gb = delta.sum(axis=0)
                    delta = delta @ self.weights_[idx].T

                    m_w[idx] = beta1 * m_w[idx] + (1.0 - beta1) * gw
                    v_w[idx] = beta2 * v_w[idx] + (1.0 - beta2) * (gw * gw)
                    self.weights_[idx] -= self.lr * (m_w[idx] / bc1) / (np.sqrt(v_w[idx] / bc2) + eps)

                    m_b[idx] = beta1 * m_b[idx] + (1.0 - beta1) * gb
                    v_b[idx] = beta2 * v_b[idx] + (1.0 - beta2) * (gb * gb)
                    self.biases_[idx] -= self.lr * (m_b[idx] / bc1) / (np.sqrt(v_b[idx] / bc2) + eps)

            cal_recon = self.reconstruct(xc)
            cal_mse = float(np.mean((cal_recon - xc) ** 2))
            if cal_mse < best_cal_loss - 1e-5:
                best_cal_loss = cal_mse
                best_weights = [w.copy() for w in self.weights_]
                best_biases = [b.copy() for b in self.biases_]
                stale_epochs = 0
            else:
                stale_epochs += 1
                if stale_epochs >= self.patience:
                    break

        self.weights_ = best_weights
        self.biases_ = best_biases
        self.best_cal_mse_ = best_cal_loss

        residuals_fit = self.reconstruct(xf) - xf
        self._fit_error_metric(residuals_fit)

        cal_scores = self.score(xc)
        self.threshold_ = split_conformal_threshold(cal_scores, alpha=self.alpha)
        return self

    def score(self, x: np.ndarray) -> np.ndarray:
        """Retorna score escalar de anomalia por timestamp (Mahalanobis regularizada ou RMSE)."""
        x_arr = np.asarray(x, dtype=float)
        residuals = self.reconstruct(x_arr) - x_arr
        if self.score_metric == "mahalanobis" and self.err_mean_ is not None and self.inv_cov_ is not None:
            centered = residuals - self.err_mean_
            quad = np.einsum("ij,jk,ik->i", centered, self.inv_cov_, centered)
            return np.sqrt(np.maximum(0.0, quad))
        return np.sqrt(np.mean(residuals**2, axis=1))

    def predict_anomalies(self, x: np.ndarray) -> np.ndarray:
        return self.score(x) > self.threshold_


class ConformalPCANBM:
    """Baseline 1 (Liu et al., 2026): PCA (99% variância) + erro MSE + limiar split-conformal."""

    def __init__(self, variance_ratio: float = 0.99, alpha: float = 0.02) -> None:
        self.variance_ratio = float(variance_ratio)
        self.alpha = float(alpha)
        self.pca_: PCA | None = None
        self.threshold_: float = 0.0

    def fit(self, x_fit: np.ndarray, x_cal: np.ndarray) -> ConformalPCANBM:
        self.pca_ = PCA(n_components=self.variance_ratio, svd_solver="full")
        self.pca_.fit(x_fit)
        cal_scores = self.score(x_cal)
        self.threshold_ = split_conformal_threshold(cal_scores, alpha=self.alpha)
        return self

    def reconstruct(self, x: np.ndarray) -> np.ndarray:
        assert self.pca_ is not None
        return self.pca_.inverse_transform(self.pca_.transform(x))

    def score(self, x: np.ndarray) -> np.ndarray:
        x_arr = np.asarray(x, dtype=float)
        err = x_arr - self.reconstruct(x_arr)
        return np.mean(err**2, axis=1)

    def predict_anomalies(self, x: np.ndarray) -> np.ndarray:
        return self.score(x) > self.threshold_


class IsolationForestNBM:
    """Baseline 2 (Gück et al., 2024): PCA (99%) + Isolation Forest calibrado no bloco disjunto."""

    def __init__(
        self,
        variance_ratio: float = 0.99,
        n_estimators: int = 100,
        alpha: float = 0.02,
        random_state: int = 42,
    ) -> None:
        self.variance_ratio = float(variance_ratio)
        self.n_estimators = int(n_estimators)
        self.alpha = float(alpha)
        self.random_state = int(random_state)
        self.pca_: PCA | None = None
        self.iforest_: IsolationForest | None = None
        self.threshold_: float = 0.0

    def fit(self, x_fit: np.ndarray, x_cal: np.ndarray) -> IsolationForestNBM:
        self.pca_ = PCA(n_components=self.variance_ratio, svd_solver="full")
        z_fit = self.pca_.fit_transform(x_fit)
        self.iforest_ = IsolationForest(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
            n_jobs=1,
        )
        self.iforest_.fit(z_fit)
        cal_scores = self.score(x_cal)
        self.threshold_ = split_conformal_threshold(cal_scores, alpha=self.alpha)
        return self

    def score(self, x: np.ndarray) -> np.ndarray:
        assert self.pca_ is not None and self.iforest_ is not None
        z = self.pca_.transform(x)
        # Inverte o sinal de score_samples para que valores MAIORES sejam mais anômalos
        return -self.iforest_.score_samples(z)

    def predict_anomalies(self, x: np.ndarray) -> np.ndarray:
        return self.score(x) > self.threshold_
