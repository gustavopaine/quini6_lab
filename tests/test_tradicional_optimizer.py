from unittest.mock import patch

import pandas as pd

from src.models.tradicional_optimizer import optimize_tradicional_hybrid


def _synthetic_df_with_known_composition() -> pd.DataFrame:
    """
    Historial sintético diseñado para que la composición de
    optimize_tradicional_hybrid() sea determinista y conocida, sin
    depender de la parte aleatoria de optimize_tradicional_quantum()
    (que se reemplaza con un mock fijo en los tests).

    - 10, 20, 30 y 40 aparecen en TODAS las filas -> con
      quantum_combination=[10,20,30,40,41,42] (mockeado), estos 4 son
      "strong_numbers" (mayor frecuencia) y 41/42 son "weak_numbers"
      (frecuencia 0, ni siquiera aparecen en el dataset).
    - 5 co-ocurre con el grupo fuerte en 18 de 23 filas, 6 co-ocurre en
      15 -- ambos muy por encima de cualquier otro número (que
      co-ocurre como máximo 1 vez) -- para que find_quantum_correlated_
      numbers() devuelva determinísticamente [5, 6] en ese orden.
    """
    rows = []
    for _ in range(15):
        rows.append((10, 20, 30, 40, 5, 6))
    for a in [22, 23, 24]:
        rows.append((10, 20, 30, 40, 5, a))
    for a, b in [(11, 12), (13, 14), (15, 16), (17, 18), (19, 21)]:
        rows.append((10, 20, 30, 40, a, b))

    df = pd.DataFrame(rows, columns=["n1", "n2", "n3", "n4", "n5", "n6"])
    df.insert(0, "fecha", pd.date_range("2024-01-01", periods=len(df), freq="4D").astype(str))
    return df


def _optimize_with_fixed_quantum_step(df):
    with patch(
        "src.models.tradicional_optimizer.optimize_tradicional_quantum",
        return_value=[10, 20, 30, 40, 41, 42],
    ):
        return optimize_tradicional_hybrid(df, n=6)


def test_optimize_tradicional_hybrid_returns_same_six_numbers_every_call():
    df = _synthetic_df_with_known_composition()
    first = _optimize_with_fixed_quantum_step(df)
    second = _optimize_with_fixed_quantum_step(df)
    assert sorted(first) == sorted(second) == [5, 6, 10, 20, 30, 40]


def test_optimize_tradicional_hybrid_preserves_strong_then_correlated_order():
    """
    Regresión: mismo bug que en aggressive_tradicional_optimizer.py
    (ver tests/test_aggressive_tradicional_optimizer.py). La función
    arma refined_combination = strong_numbers + correlated (orden
    intencional: primero los números "fuertes" del paso cuántico,
    después los correlacionados por entrelazamiento estadístico), pero
    deduplicaba con list(set(refined_combination)) antes de recortar a
    n -- como los sets de Python no conservan el orden de inserción, el
    resultado final quedaba en un orden esencialmente arbitrario.
    """
    df = _synthetic_df_with_known_composition()
    result = _optimize_with_fixed_quantum_step(df)

    # Orden esperado exacto: 4 "fuertes" (10, 20, 30, 40), luego los
    # 2 correlacionados por entrelazamiento (5, 6).
    assert result == [10, 20, 30, 40, 5, 6]
