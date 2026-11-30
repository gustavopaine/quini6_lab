"""
frequency_model.py

Modelo predictivo basado en frecuencia (números que más han salido).
NO predice el futuro.
Genera una señal de "números calientes".

Función doctrinaria:
- Identificar patrones de frecuencia histórica
- Establecer baseline estadístico
- Complementar otros modelos
"""

import pandas as pd

from src.models._history import draws_array, frequency_counts, rank_numbers


def calculate_frequency_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Frecuencia relativa de cada número que apareció en el historial.

    Orden: frecuencia descendente y, ante empate, número ascendente (criterio
    explícito y reproducible). Los números que nunca salieron no se listan.

    Returns:
        pd.DataFrame: columnas ['numero', 'frequency_score']
    """
    counts = frequency_counts(draws_array(df))
    total = counts.sum()
    order = rank_numbers(counts.astype(float))
    rows = [(n, counts[n] / total) for n in order if counts[n] > 0] if total else []
    return pd.DataFrame(rows, columns=["numero", "frequency_score"])


def get_top_frequency_numbers(df: pd.DataFrame, n: int = 6) -> list:
    """
    Obtiene los n números con mayor frecuencia.

    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver

    Returns:
        list: Lista de números ordenados por frecuencia
    """
    freq_df = calculate_frequency_scores(df)
    top_numbers = freq_df.head(n)["numero"].tolist()
    return top_numbers


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data

    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")

    # Calcular frecuencia
    freq_df = calculate_frequency_scores(df)

    print("\n📊 TOP 10 NÚMEROS POR FRECUENCIA")
    print("=" * 40)
    for idx, row in freq_df.head(10).iterrows():
        print(
            f"{idx + 1:2d}. Número {int(row['numero']):2d} - Frecuencia: {row['frequency_score']:.4f}"
        )

    print(f"\n🎯 Top 6 sugeridos por frecuencia: {get_top_frequency_numbers(df, n=6)}")
