"""
stability_monitor.py

¿El ranking del ensemble es más estable en el tiempo de lo que sería por azar?

v1.5.0 - rediseño. Defectos corregidos de la versión anterior:

1. La "entropía" era ln(10) = 2,303 constante (logaritmo del tamaño del top),
   así que el criterio nunca alcanzaba el umbral de 3,40 y la decisión era
   siempre INVALID. Ahora es la entropía de Shannon de la distribución de
   frecuencias de la ventana base, normalizada a [0, 1] (1 = uniforme).
2. Las ventanas eran anidadas (las últimas 30 dentro de las últimas 50) y la
   ventana base se comparaba consigo misma (solapamiento 1,0) dentro del
   promedio: la persistencia quedaba inflada por construcción. Ahora se
   comparan ventanas consecutivas SIN superposición.
3. No había referencia contra el azar. Ahora se calcula la misma métrica sobre
   historiales simulados de sorteos uniformes (con semilla) y se reporta un
   p-valor: si la persistencia observada es compatible con el azar, no es una
   señal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.models._history import NUMBER_COLUMNS, draws_array, frequency_counts
from src.models.ensemble_model import get_ensemble_recommendation
from src.rules import NUMBERS_PER_DRAW, UNIVERSE_SIZE

DEFAULT_WINDOWS = (30, 50, 100)
DEFAULT_TOP_K = 10
DEFAULT_SIMULATIONS = 100
DEFAULT_SEED = 20261130


def normalized_entropy(arr: np.ndarray) -> float:
    """Entropía de Shannon de las frecuencias 00-45, dividida por ln(46). 1 = uniforme perfecta."""
    counts = frequency_counts(arr).astype(float)
    total = counts.sum()
    if total == 0:
        return 0.0
    p = counts[counts > 0] / total
    return float(-(p * np.log(p)).sum() / np.log(UNIVERSE_SIZE))


def _as_df(arr: np.ndarray) -> pd.DataFrame:
    df = pd.DataFrame(arr, columns=NUMBER_COLUMNS)
    df.insert(
        0, "fecha", pd.date_range("2000-01-02", periods=len(arr), freq="3D").strftime("%Y-%m-%d")
    )
    return df


def calculate_windowed_ensembles(
    df: pd.DataFrame, window_sizes=DEFAULT_WINDOWS, top_k: int = DEFAULT_TOP_K
) -> dict:
    """Top-k del ensemble en las últimas W filas, para cada W (descriptivo; ventanas anidadas)."""
    df_sorted = df.sort_values("fecha").reset_index(drop=True)
    out = {}
    for w in window_sizes:
        out[w] = get_ensemble_recommendation(df_sorted.tail(w), n=top_k) if len(df_sorted) else []
    return out


def disjoint_window_overlaps(
    arr: np.ndarray, window_sizes=DEFAULT_WINDOWS, top_k: int = DEFAULT_TOP_K
) -> list[dict]:
    """Solapamiento del top-k entre los últimos W sorteos y los W anteriores (sin superposición)."""
    out = []
    for w in window_sizes:
        if len(arr) < 2 * w:
            continue
        recent = set(get_ensemble_recommendation(_as_df(arr[-w:]), n=top_k))
        previous = set(get_ensemble_recommendation(_as_df(arr[-2 * w : -w]), n=top_k))
        out.append({"window": w, "overlap_with_base": len(recent & previous) / top_k})
    return out


def _persistence(overlaps: list[dict]) -> float | None:
    return float(np.mean([o["overlap_with_base"] for o in overlaps])) if overlaps else None


def persistence_null_test(
    n_draws: int,
    observed: float,
    window_sizes=DEFAULT_WINDOWS,
    top_k: int = DEFAULT_TOP_K,
    n_simulations: int = DEFAULT_SIMULATIONS,
    seed: int = DEFAULT_SEED,
) -> dict:
    """p-valor Monte Carlo: P(persistencia >= observada | sorteos uniformes e independientes)."""
    rng = np.random.default_rng(seed)
    sims = []
    for _ in range(n_simulations):
        arr = np.array(
            [
                np.sort(rng.choice(UNIVERSE_SIZE, NUMBERS_PER_DRAW, replace=False))
                for _ in range(n_draws)
            ]
        )
        sims.append(_persistence(disjoint_window_overlaps(arr, window_sizes, top_k)))
    sims = np.array([s for s in sims if s is not None])
    p = (1 + int((sims >= observed - 1e-12).sum())) / (1 + len(sims))
    return {
        "p_value": p,
        "null_mean": float(sims.mean()),
        "null_p95": float(np.percentile(sims, 95)),
        "n_simulations": len(sims),
    }


def calculate_stability_metrics(
    df: pd.DataFrame,
    window_sizes=DEFAULT_WINDOWS,
    top_k: int = DEFAULT_TOP_K,
    n_simulations: int = DEFAULT_SIMULATIONS,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Métricas de estabilidad con su referencia contra el azar.

    Claves (compatibles con decision_validity/decision_report):
    persistence_mean, robustness, entropy, window_sensitivity, y además
    persistence_p_value, null_persistence_mean, null_persistence_p95,
    expected_overlap_random, n_simulations, base_window.
    """
    df_sorted = df.sort_values("fecha").reset_index(drop=True)
    arr = draws_array(df_sorted)
    overlaps = disjoint_window_overlaps(arr, window_sizes, top_k)
    base_window = min(window_sizes) if window_sizes else len(arr)
    metrics = {
        "window_sensitivity": overlaps,
        "persistence_mean": _persistence(overlaps),
        "robustness": min((o["overlap_with_base"] for o in overlaps), default=None),
        "entropy": normalized_entropy(arr[-base_window:]) if len(arr) else None,
        "expected_overlap_random": top_k / UNIVERSE_SIZE,
        "base_window": base_window,
        "persistence_p_value": None,
        "null_persistence_mean": None,
        "null_persistence_p95": None,
        "n_simulations": 0,
    }
    if metrics["persistence_mean"] is not None and n_simulations > 0:
        null = persistence_null_test(
            len(arr), metrics["persistence_mean"], window_sizes, top_k, n_simulations, seed
        )
        metrics.update(
            persistence_p_value=null["p_value"],
            null_persistence_mean=null["null_mean"],
            null_persistence_p95=null["null_p95"],
            n_simulations=null["n_simulations"],
        )
    return metrics


def detect_structural_breaks(
    df: pd.DataFrame, alpha: float = 0.05, n_permutations: int = 999, seed: int = DEFAULT_SEED
) -> dict:
    """Cambio entre mitades del historial (prueba de permutación) + diferencia descriptiva de ensembles."""
    from src.analysis.drift_detector import detect_drift_between_periods

    df_sorted = df.sort_values("fecha").reset_index(drop=True)
    if len(df_sorted) < 20:
        return {"structural_break_detected": False, "confidence": 0.0, "p_value": None}
    test = detect_drift_between_periods(
        df_sorted, alpha=alpha, n_permutations=n_permutations, seed=seed
    )
    mid = len(df_sorted) // 2
    first = set(get_ensemble_recommendation(df_sorted.head(mid), n=DEFAULT_TOP_K))
    second = set(get_ensemble_recommendation(df_sorted.tail(len(df_sorted) - mid), n=DEFAULT_TOP_K))
    union = first | second
    return {
        "structural_break_detected": test["drift_detected"],
        "confidence": test["confidence"],
        "p_value": test["p_value"],
        "change_ratio": len(first ^ second) / len(union) if union else 0.0,
        "first_half_ensemble": sorted(first),
        "second_half_ensemble": sorted(second),
    }


def evaluate_stability_status(stability_metrics: dict, config: dict = None) -> str:
    """STABLE solo si la persistencia supera al azar con significación estadística."""
    alpha = (config or {}).get("analysis", {}).get("stability_monitor", {}).get("alpha", 0.05)
    p = stability_metrics.get("persistence_p_value")
    if p is None:
        return "INSUFFICIENT_DATA"
    return "STABLE" if p < alpha else "COMPATIBLE_WITH_CHANCE"


def run_advanced_stability_analysis(df: pd.DataFrame, config: dict = None) -> dict:
    cfg = (config or {}).get("analysis", {}).get("stability_monitor", {})
    window_sizes = tuple(cfg.get("window_sizes", DEFAULT_WINDOWS))
    top_k = cfg.get("top_k", DEFAULT_TOP_K)
    n_sims = cfg.get("n_simulations", DEFAULT_SIMULATIONS)
    seed = cfg.get("seed", DEFAULT_SEED)
    alpha = cfg.get("alpha", 0.05)

    metrics = calculate_stability_metrics(df, window_sizes, top_k, n_sims, seed)
    return {
        "stability_metrics": metrics,
        "windowed_ensembles": calculate_windowed_ensembles(df, window_sizes, top_k),
        "structural_analysis": detect_structural_breaks(df, alpha=alpha, seed=seed),
        "stability_status": evaluate_stability_status(metrics, config),
        "config_used": {
            "window_sizes": list(window_sizes),
            "top_k": top_k,
            "n_simulations": n_sims,
            "seed": seed,
            "alpha": alpha,
        },
    }
