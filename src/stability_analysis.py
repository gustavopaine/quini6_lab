import pandas as pd
import numpy as np

from src.data_loader import load_raw_data
from src.probabilistic_filter import (
    global_frequencies,
    window_frequencies,
    probabilistic_score,
    select_top_numbers,
)

# ============================
# CONFIGURACIÓN GENERAL
# ============================

DRAW_COLUMNS = ["n1", "n2", "n3", "n4", "n5", "n6"]
TOP_K = 12
WINDOW_BASE = 50
ALPHA = 0.65


# ============================
# MÉTRICA 1: PERSISTENCIA
# ============================


def jaccard_index(set_a: set, set_b: set) -> float:
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def persistence_test(df: pd.DataFrame, step: int = 1) -> pd.DataFrame:
    """
    Mide la persistencia del criterio entre ventanas consecutivas
    """
    results = []

    for i in range(WINDOW_BASE, len(df) - step):
        df_prev = df.iloc[:i]
        df_next = df.iloc[: i + step]

        scored_prev = probabilistic_score(
            global_frequencies(df_prev),
            window_frequencies(df_prev, WINDOW_BASE),
            alpha=ALPHA,
        )

        scored_next = probabilistic_score(
            global_frequencies(df_next),
            window_frequencies(df_next, WINDOW_BASE),
            alpha=ALPHA,
        )

        top_prev = set(select_top_numbers(scored_prev, TOP_K)["numero"])
        top_next = set(select_top_numbers(scored_next, TOP_K)["numero"])

        results.append({"index": i, "jaccard": jaccard_index(top_prev, top_next)})

    return pd.DataFrame(results)


# ============================
# MÉTRICA 2: SENSIBILIDAD A VENTANA
# ============================


def window_sensitivity_test(df: pd.DataFrame, windows=(30, 50, 100)) -> pd.DataFrame:
    """
    Evalúa estabilidad del ranking al cambiar la ventana temporal
    """
    rankings = {}

    for w in windows:
        scored = probabilistic_score(
            global_frequencies(df), window_frequencies(df, window=w), alpha=ALPHA
        )
        rankings[w] = scored["numero"].head(TOP_K).tolist()

    base = set(rankings[windows[0]])
    results = []

    for w, nums in rankings.items():
        results.append(
            {"window": w, "overlap_with_base": len(base & set(nums)) / TOP_K}
        )

    return pd.DataFrame(results)


# ============================
# MÉTRICA 3: ENTROPÍA
# ============================


def entropy_of_selection(scored_df: pd.DataFrame, k: int = TOP_K) -> float:
    """
    Calcula entropía de Shannon del conjunto seleccionado
    """
    subset = scored_df.head(k)
    probs = subset["score"].values
    probs = probs / probs.sum()

    return -np.sum(probs * np.log2(probs))


# ============================
# MÉTRICA 4: ROBUSTEZ A PERTURBACIONES
# ============================


def perturbation_test(df: pd.DataFrame) -> float:
    """
    Quita un sorteo y mide cuánto cambia el TOP-K
    """
    base_scored = probabilistic_score(
        global_frequencies(df), window_frequencies(df, WINDOW_BASE), alpha=ALPHA
    )

    base_set = set(select_top_numbers(base_scored, TOP_K)["numero"])

    df_perturbed = df.iloc[:-1]

    perturbed_scored = probabilistic_score(
        global_frequencies(df_perturbed),
        window_frequencies(df_perturbed, WINDOW_BASE),
        alpha=ALPHA,
    )

    perturbed_set = set(select_top_numbers(perturbed_scored, TOP_K)["numero"])

    return jaccard_index(base_set, perturbed_set)


# ============================
# API PARA ORQUESTADOR
# ============================


def run_stability_analysis(df: pd.DataFrame):
    """
    Ejecuta el análisis de estabilidad sobre un DataFrame ya cargado
    y devuelve métricas estructuradas para el orquestador.
    """

    persistence_df = persistence_test(df)
    sensitivity_df = window_sensitivity_test(df)

    scored = probabilistic_score(
        global_frequencies(df), window_frequencies(df, WINDOW_BASE), alpha=ALPHA
    )

    return {
        "persistence_mean": (
            None if persistence_df.empty else persistence_df["jaccard"].mean()
        ),
        "window_sensitivity": sensitivity_df,
        "entropy": entropy_of_selection(scored),
        "robustness": perturbation_test(df),
    }


# ============================
# MAIN (EJECUCIÓN DIRECTA)
# ============================


def main():
    print("📐 Iniciando análisis de estabilidad del criterio...\n")

    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")

    print(f"✅ Datos cargados ({len(df)} sorteos)\n")

    # 1. Persistencia
    persistence_df = persistence_test(df)

    print("🔁 Persistencia del criterio (Jaccard promedio):")
    if persistence_df.empty:
        print("⚠️ Historial insuficiente para evaluar persistencia temporal\n")
    else:
        print(persistence_df["jaccard"].mean(), "\n")

    # 2. Sensibilidad a ventana
    sensitivity_df = window_sensitivity_test(df)
    print("🪟 Sensibilidad a la ventana temporal:")
    print(sensitivity_df, "\n")

    # 3. Entropía
    scored = probabilistic_score(
        global_frequencies(df), window_frequencies(df, WINDOW_BASE), alpha=ALPHA
    )

    entropy_value = entropy_of_selection(scored)
    print("📊 Entropía del conjunto seleccionado:")
    print(entropy_value, "\n")

    # 4. Robustez
    robustness = perturbation_test(df)
    print("🧱 Robustez ante perturbaciones (Jaccard):")
    print(robustness, "\n")

    print("✅ Análisis de estabilidad COMPLETO. Criterio evaluado, no el azar.")


if __name__ == "__main__":
    main()
