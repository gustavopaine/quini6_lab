import pandas as pd

from src.models.aggressive_tradicional_optimizer import optimize_tradicional_aggressive


def _synthetic_df_with_known_composition() -> pd.DataFrame:
    """
    Historial sintético diseñado para que la composición de
    optimize_tradicional_aggressive() sea determinista y conocida:

    - 40 y 41 salen en las 8 filas -> son los 2 "calientes" (hot_numbers[:2]).
    - 20 sale en las 8 filas junto a 40 y 41 -> mayor co-ocurrencia -> wildcard.
    - 0, 1 y 2 nunca aparecen -> "fríos emergentes" (cold_numbers[:3]),
      y son justamente los de valor numérico más bajo entre los que nunca
      salieron, para que un dedup por set() (que en CPython tiende a un
      orden ascendente para enteros chicos) los deje ANTES que 40/41 y
      así se note la diferencia con el orden intencional.
    - El resto de los números (10-19, 21-34) aparecen una sola vez cada
      uno, solo para completar los 6 números por sorteo.
    """
    rows = [
        (40, 41, 20, 10, 11, 12),
        (40, 41, 20, 13, 14, 15),
        (40, 41, 20, 16, 17, 18),
        (40, 41, 20, 19, 21, 22),
        (40, 41, 20, 23, 24, 25),
        (40, 41, 20, 26, 27, 28),
        (40, 41, 20, 29, 30, 31),
        (40, 41, 20, 32, 33, 34),
    ]
    df = pd.DataFrame(rows, columns=["n1", "n2", "n3", "n4", "n5", "n6"])
    df.insert(0, "fecha", pd.date_range("2024-01-01", periods=len(df), freq="4D").astype(str))
    return df


def test_optimize_tradicional_aggressive_returns_same_six_numbers_every_call():
    df = _synthetic_df_with_known_composition()
    first = optimize_tradicional_aggressive(df, n=6)
    second = optimize_tradicional_aggressive(df, n=6)
    assert sorted(first) == sorted(second) == [0, 1, 2, 20, 40, 41]


def test_optimize_tradicional_aggressive_preserves_hot_cold_wildcard_priority_order():
    """
    Regresión: la función documenta su composición como
    "2 caliente + 3 frío emergente + 1 wildcard" (ver docstring del
    módulo), y ese orden es el que decision_report.py presenta como
    "números priorizados". Antes de este fix, la línea final hacía
    `list(set(combination))[:6]`, y como los sets de Python no
    conservan el orden de inserción, el resultado terminaba en un
    orden esencialmente arbitrario (para estos números, ascendente),
    contradiciendo la propia composición que la función dice construir.
    """
    df = _synthetic_df_with_known_composition()
    result = optimize_tradicional_aggressive(df, n=6)

    # Orden esperado exacto: 2 calientes (40, 41), 3 fríos (0, 1, 2), wildcard (20).
    assert result == [40, 41, 0, 1, 2, 20]
