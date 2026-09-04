import pandas as pd
import numpy as np
from src.data_loader import load_raw_data

# ============================
# CONFIGURACIÓN GENERAL
# ============================
TOTAL_NUMBERS = 45
DRAW_COLUMNS = ["n1", "n2", "n3", "n4", "n5", "n6"]


# ============================
# FRECUENCIA GLOBAL
# ============================
def global_frequencies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula frecuencia absoluta y probabilidad empírica
    sobre todo el histórico disponible.
    """
    numbers = df[DRAW_COLUMNS].values.flatten()

    freq = pd.Series(numbers).value_counts().sort_index()
    freq = freq.reindex(range(1, TOTAL_NUMBERS + 1), fill_value=0)

    result = pd.DataFrame(
        {
            "numero": freq.index,
            "frecuencia_global": freq.values,
            "probabilidad_global": freq.values / freq.sum(),
        }
    )

    return result


# ============================
# FRECUENCIA POR VENTANA MÓVIL
# ============================
def window_frequencies(df: pd.DataFrame, window: int = 50) -> pd.DataFrame:
    """
    Analiza frecuencia y probabilidad en los últimos N sorteos.

    Raises:
        ValueError: si window <= 0 ("los últimos 0 sorteos" no tiene una
            distribución de frecuencia con sentido; sin esta validación,
            freq.sum() da 0 y probabilidad_window queda en NaN silenciosamente).
    """
    if window <= 0:
        raise ValueError(f"window debe ser positivo, se recibió window={window}.")

    recent = df.tail(window)

    numbers = recent[DRAW_COLUMNS].values.flatten()

    freq = pd.Series(numbers).value_counts().sort_index()
    freq = freq.reindex(range(1, TOTAL_NUMBERS + 1), fill_value=0)

    result = pd.DataFrame(
        {
            "numero": freq.index,
            "frecuencia_window": freq.values,
            "probabilidad_window": freq.values / freq.sum(),
        }
    )

    return result


# ============================
# SCORE PROBABILÍSTICO COMPUESTO
# ============================
def probabilistic_score(
    global_df: pd.DataFrame, window_df: pd.DataFrame, alpha: float = 0.6
) -> pd.DataFrame:
    """
    Combina probabilidad histórica y reciente.

    score = α * prob_reciente + (1 - α) * prob_histórica
    """
    merged = global_df.merge(window_df, on="numero", how="inner")

    merged["score"] = (
        alpha * merged["probabilidad_window"]
        + (1 - alpha) * merged["probabilidad_global"]
    )

    return merged.sort_values("score", ascending=False)


# ============================
# SELECCIÓN FINAL DE NÚMEROS
# ============================
def select_top_numbers(scored_df: pd.DataFrame, k: int = 12) -> pd.DataFrame:
    """
    Selecciona los K números con mayor score probabilístico.
    """
    return scored_df.head(k).reset_index(drop=True)


# ============================
# API DE ALTO NIVEL (PARA RUN_CHECK / ENSEMBLE)
# ============================
def compute_probabilistic_scores(
    df: pd.DataFrame, window: int = 50, alpha: float = 0.65, top_k: int = 12
) -> pd.DataFrame:
    """
    Ejecuta el pipeline probabilístico completo y devuelve
    los números más consistentes según frecuencia histórica
    y reciente.
    """
    global_df = global_frequencies(df)
    window_df = window_frequencies(df, window=window)

    scored_df = probabilistic_score(global_df, window_df, alpha=alpha)

    top_numbers = select_top_numbers(scored_df, k=top_k)

    return top_numbers


# ============================
# EJECUCIÓN DIRECTA (SCRIPT)
# ============================
def main():
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")

    print("✅ Datos cargados")

    top_numbers = compute_probabilistic_scores(df, window=50, alpha=0.65, top_k=12)

    print("\n🎯 Números con mayor consistencia probabilística:")
    print(top_numbers[["numero", "frecuencia_global", "frecuencia_window", "score"]])


if __name__ == "__main__":
    main()
