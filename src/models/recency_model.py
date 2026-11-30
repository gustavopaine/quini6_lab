"""
recency_model.py

Modelo predictivo basado en recencia (antigüedad de la última aparición).
NO predice el futuro.
Genera una señal de "números fríos" que podrían estar "calientes".

Función doctrinaria:
- Complementar el modelo de frecuencia
- Aportar perspectiva temporal
- Evitar sobreexplotación de números calientes
"""

import numpy as np
import pandas as pd

from src.models._history import draws_array, draws_since_last_seen, rank_numbers
from src.rules import UNIVERSE_SIZE


def calculate_last_appearance(df: pd.DataFrame) -> pd.DataFrame:
    """
    Última aparición de cada número del universo (00-45).

    Columnas: ['numero', 'ultima_aparicion', 'dias_sin_salir', 'sorteos_sin_salir'].
    ``sorteos_sin_salir`` es la medida principal: no depende de huecos en el
    calendario del dataset (``dias_sin_salir`` sí, por eso es solo descriptiva).
    Un número que nunca salió tiene ``ultima_aparicion`` nula y
    ``sorteos_sin_salir = len(df)``.
    """
    arr = draws_array(df)
    fechas = (
        pd.to_datetime(df["fecha"]).reset_index(drop=True)
        if len(df)
        else pd.Series([], dtype="datetime64[ns]")
    )
    latest = fechas.max() if len(df) else pd.NaT
    since = draws_since_last_seen(arr)
    rows = []
    for num in range(UNIVERSE_SIZE):
        s_draws = int(since[num])
        if s_draws < len(arr):
            last = fechas.iloc[len(arr) - 1 - s_draws]
            dias = int((latest - last).days)
        else:
            last, dias = pd.NaT, None
        rows.append(
            {
                "numero": num,
                "ultima_aparicion": last,
                "dias_sin_salir": dias,
                "sorteos_sin_salir": s_draws,
            }
        )
    return pd.DataFrame(rows)


def calculate_recency_scores(df: pd.DataFrame, decay_factor: float = 0.95) -> pd.DataFrame:
    """
    Puntaje de recencia ("atraso") de cada número, medido en sorteos.

    score = 1 - decay_factor ** sorteos_sin_salir, normalizado a [0, 1].
    Con decay_factor >= 1 se usa directamente ``sorteos_sin_salir``.
    Orden: puntaje descendente; empate por número ascendente.

    ADVERTENCIA: que un número "esté atrasado" no aumenta su probabilidad de
    salir en un sorteo independiente (falacia del jugador). Es una señal
    descriptiva para el laboratorio de estrategias, no una predicción.

    Returns:
        pd.DataFrame: ['numero', 'recency_score', 'dias_sin_salir', 'sorteos_sin_salir']
    """
    last = calculate_last_appearance(df)
    k = last["sorteos_sin_salir"].astype(float)
    score = k if decay_factor >= 1.0 else 1 - np.power(decay_factor, k)
    mx = score.max()
    last["recency_score"] = score / mx if mx > 0 else score
    order = rank_numbers(last["recency_score"].to_numpy())
    return (
        last.set_index("numero")
        .loc[order]
        .reset_index()[["numero", "recency_score", "dias_sin_salir", "sorteos_sin_salir"]]
    )


def get_top_recency_numbers(df: pd.DataFrame, n: int = 6, decay_factor: float = 0.95) -> list:
    """
    Obtiene los n números con mayor puntuación de recencia.

    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver
        decay_factor (float): Factor de decaimiento

    Returns:
        list: Lista de números ordenados por recencia
    """
    recency_df = calculate_recency_scores(df, decay_factor)
    top_numbers = recency_df.head(n)["numero"].tolist()
    return top_numbers


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data

    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")

    # Calcular recencia
    recency_scores = calculate_recency_scores(df, decay_factor=0.95)

    print("\n📊 TOP 10 NÚMEROS POR RECENCIA (MÁS FRÍOS)")
    print("=" * 50)
    for idx, row in recency_scores.head(10).iterrows():
        print(
            f"{idx + 1:2d}. Número {int(row['numero']):2d} - Score: {row['recency_score']:.4f} "
            f"- Sorteos sin salir: {int(row['sorteos_sin_salir'])}"
        )

    print(f"\n🎯 Top 6 sugeridos por recencia: {get_top_recency_numbers(df, n=6)}")
