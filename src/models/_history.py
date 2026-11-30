"""Utilidades vectorizadas sobre el historial de sorteos (fecha, n1..n6).

Centralizan los cálculos que antes cada modelo repetía con ``iterrows`` y que
hacían el backtest O(n²) muy lento con históricos largos.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.rules import NUMBERS_PER_DRAW, UNIVERSE_SIZE

NUMBER_COLUMNS = [f"n{i}" for i in range(1, NUMBERS_PER_DRAW + 1)]


def draws_array(df: pd.DataFrame) -> np.ndarray:
    """Matriz (sorteos x 6) de enteros, en el orden cronológico del DataFrame."""
    if len(df) == 0:
        return np.zeros((0, NUMBERS_PER_DRAW), dtype=int)
    return df[NUMBER_COLUMNS].to_numpy(dtype=int)


def frequency_counts(arr: np.ndarray) -> np.ndarray:
    """Apariciones de cada número 0..45 (incluye ceros)."""
    return np.bincount(arr.ravel(), minlength=UNIVERSE_SIZE)[:UNIVERSE_SIZE]


def draws_since_last_seen(arr: np.ndarray) -> np.ndarray:
    """Sorteos transcurridos desde la última aparición de cada número.

    0 = salió en el último sorteo. Un número que nunca salió recibe
    ``len(arr)`` (más que cualquier número visto), para que el criterio sea
    explícito en vez de excluirlo.
    """
    n = len(arr)
    last = np.full(UNIVERSE_SIZE, -1)
    for i, row in enumerate(arr):
        last[row] = i
    out = np.where(last >= 0, (n - 1) - last, n)
    return out


def cooccurrence_matrix(arr: np.ndarray) -> np.ndarray:
    """Matriz simétrica 46x46 de veces que dos números salieron juntos (diagonal 0)."""
    onehot = np.zeros((len(arr), UNIVERSE_SIZE), dtype=np.int64)
    if len(arr):
        onehot[np.arange(len(arr))[:, None], arr] = 1
    m = onehot.T @ onehot
    np.fill_diagonal(m, 0)
    return m


def rank_numbers(scores: np.ndarray, descending: bool = True) -> list[int]:
    """Ordena 0..45 por puntaje con desempate explícito por número ascendente."""
    numbers = np.arange(len(scores))
    key = -scores if descending else scores
    order = np.lexsort((numbers, key))
    return [int(x) for x in order]
