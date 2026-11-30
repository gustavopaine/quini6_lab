"""
drift_detector.py

¿La distribución de números cambió entre dos períodos?

v1.5.0 - rediseño estadístico. La versión anterior declaraba "deriva" cuando
una distancia superaba un umbral fijo (0,10); con muestras de este tamaño esa
distancia supera 0,10 por puro azar en prácticamente el 100 % de los casos, así
que el detector siempre informaba deriva. Ahora se usa una **prueba de
permutación** del estadístico chi-cuadrado de homogeneidad:

- H0: los dos períodos provienen del mismo sorteo (mismas probabilidades).
- Se permutan los sorteos completos entre períodos (respeta que los 6 números
  de un sorteo salen sin reposición) y se cuenta cuántas veces el estadístico
  permutado es >= al observado.
- ``drift_detected`` = p < alpha. Con un sorteo justo, eso ocurre ~alpha de
  las veces (falsos positivos controlados).

Resultado esperado con datos reales de un sorteo auditado: sin deriva.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from src.models._history import draws_array, frequency_counts
from src.rules import UNIVERSE_SIZE

DEFAULT_ALPHA = 0.05
DEFAULT_PERMUTATIONS = 999
DEFAULT_SEED = 20261130


def calculate_distribution_stats(df: pd.DataFrame) -> dict:
    """Estadísticas descriptivas de la distribución de frecuencias (00-45)."""
    freq_dist = frequency_counts(draws_array(df)).tolist()
    return {
        "frequency_distribution": freq_dist,
        "mean_frequency": float(np.mean(freq_dist)),
        "std_frequency": float(np.std(freq_dist)),
        "skewness": float(stats.skew(freq_dist)) if np.std(freq_dist) > 0 else 0.0,
        "kurtosis": float(stats.kurtosis(freq_dist)) if np.std(freq_dist) > 0 else 0.0,
        "total_draws": len(df),
        "unique_numbers": int(sum(1 for f in freq_dist if f > 0)),
    }


def _chi2_homogeneity(counts_a: np.ndarray, counts_b: np.ndarray) -> float:
    table = np.vstack([counts_a, counts_b]).astype(float)
    table = table[:, table.sum(axis=0) > 0]
    if table.shape[1] < 2:
        return 0.0
    expected = table.sum(axis=1, keepdims=True) * table.sum(axis=0, keepdims=True) / table.sum()
    return float(((table - expected) ** 2 / expected).sum())


def _onehot(arr: np.ndarray) -> np.ndarray:
    m = np.zeros((len(arr), UNIVERSE_SIZE), dtype=np.int64)
    if len(arr):
        m[np.arange(len(arr))[:, None], arr] = 1
    return m


def permutation_test(
    arr_a: np.ndarray,
    arr_b: np.ndarray,
    n_permutations: int = DEFAULT_PERMUTATIONS,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Prueba de permutación del chi-cuadrado de homogeneidad entre dos conjuntos de sorteos."""
    oh = np.vstack([_onehot(arr_a), _onehot(arr_b)])
    n_a = len(arr_a)
    observed = _chi2_homogeneity(oh[:n_a].sum(0), oh[n_a:].sum(0))
    rng = np.random.default_rng(seed)
    total = oh.sum(0)
    exceed = 0
    for _ in range(n_permutations):
        idx = rng.permutation(len(oh))[:n_a]
        ca = oh[idx].sum(0)
        if _chi2_homogeneity(ca, total - ca) >= observed - 1e-12:
            exceed += 1
    p_value = (exceed + 1) / (n_permutations + 1)
    tvd = 0.0
    sa, sb = oh[:n_a].sum(), oh[n_a:].sum()
    if sa and sb:
        tvd = 0.5 * float(np.abs(oh[:n_a].sum(0) / sa - oh[n_a:].sum(0) / sb).sum())
    return {"chi2": observed, "p_value": p_value, "n_permutations": n_permutations, "tvd": tvd}


def detect_drift_between_periods(
    df: pd.DataFrame,
    split_ratio: float = 0.5,
    alpha: float = DEFAULT_ALPHA,
    n_permutations: int = DEFAULT_PERMUTATIONS,
    seed: int = DEFAULT_SEED,
    min_draws: int = 20,
) -> dict:
    """Compara la primera parte del historial con la segunda."""
    df_sorted = df.sort_values("fecha").reset_index(drop=True)
    if len(df_sorted) < min_draws:
        return {"drift_detected": False, "confidence": 0.0, "p_value": None, "metrics": {}}
    arr = draws_array(df_sorted)
    cut = int(len(arr) * split_ratio)
    t = permutation_test(arr[:cut], arr[cut:], n_permutations, seed)
    return {
        "drift_detected": t["p_value"] < alpha,
        "confidence": 1.0 - t["p_value"],
        "p_value": t["p_value"],
        "alpha": alpha,
        "metrics": {**t, "draws_first": cut, "draws_second": len(arr) - cut},
    }


def detect_recent_drift(
    df: pd.DataFrame,
    recent_window: int = 30,
    historical_window: int = 100,
    alpha: float = DEFAULT_ALPHA,
    n_permutations: int = DEFAULT_PERMUTATIONS,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Compara los últimos `recent_window` sorteos con los `historical_window` anteriores (sin superposición)."""
    df_sorted = df.sort_values("fecha").reset_index(drop=True)
    arr = draws_array(df_sorted)
    base = {"recent_window": recent_window, "historical_window": historical_window, "alpha": alpha}
    if len(arr) < recent_window + min(historical_window, 20) or recent_window < 1:
        return {
            **base,
            "recent_drift_detected": False,
            "confidence": 0.0,
            "p_value": None,
            "metrics": {"recent": {"draws": 0}, "historical": {"draws": 0}},
            "nota": "historial insuficiente para una comparación sin superposición",
        }
    recent = arr[-recent_window:]
    hist = arr[:-recent_window][-historical_window:]
    t = permutation_test(recent, hist, n_permutations, seed)
    return {
        **base,
        "recent_drift_detected": t["p_value"] < alpha,
        "confidence": 1.0 - t["p_value"],
        "p_value": t["p_value"],
        "metrics": {**t, "recent": {"draws": len(recent)}, "historical": {"draws": len(hist)}},
    }


def run_comprehensive_drift_analysis(df: pd.DataFrame, config: dict = None) -> dict:
    """Ejecuta ambas pruebas con corrección de Bonferroni (alpha / 2 cada una)."""
    cfg = (config or {}).get("analysis", {}).get("drift_detector", {})
    alpha = cfg.get("alpha", DEFAULT_ALPHA)
    recent_window = cfg.get("recent_window", 30)
    historical_window = cfg.get("historical_window", 100)
    n_perm = cfg.get("n_permutations", DEFAULT_PERMUTATIONS)
    seed = cfg.get("seed", DEFAULT_SEED)
    per_test_alpha = alpha / 2

    period = detect_drift_between_periods(
        df, alpha=per_test_alpha, n_permutations=n_perm, seed=seed
    )
    recent = detect_recent_drift(df, recent_window, historical_window, per_test_alpha, n_perm, seed)
    return {
        "period_drift": period,
        "recent_drift": recent,
        "overall_drift_detected": bool(period["drift_detected"] or recent["recent_drift_detected"]),
        "max_confidence": max(period["confidence"], recent["confidence"]),
        "config_used": {
            "alpha": alpha,
            "alpha_por_prueba_bonferroni": per_test_alpha,
            "recent_window": recent_window,
            "historical_window": historical_window,
            "n_permutations": n_perm,
            "seed": seed,
        },
    }
