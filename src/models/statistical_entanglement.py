"""
statistical_entanglement.py

Análisis de correlaciones estadísticas (co-ocurrencia) entre números.
El nombre "entrelazamiento" es una metáfora tomada de la física
cuántica; el cálculo real es correlación clásica sobre pares de
números que aparecieron juntos en sorteos pasados. No implica ningún
mecanismo cuántico ni ventaja predictiva -- ver la advertencia en
`src/models/quantum_inspired.py` y el backtest en `src/backtesting.py`.
"""

import numpy as np

from src.models._history import cooccurrence_matrix, draws_array, frequency_counts, rank_numbers
from src.rules import NUMBERS_PER_DRAW, UNIVERSE_SIZE


def calculate_statistical_entanglement(df):
    """Información mutua puntual entre pares de números (estadística clásica, vectorizada)."""
    arr = draws_array(df)
    cooccurrence = cooccurrence_matrix(arr).astype(float)
    marginal = frequency_counts(arr).astype(float)
    total_pairs = cooccurrence.sum() / 2
    p_joint = cooccurrence / (2 * total_pairs) if total_pairs > 0 else cooccurrence
    p_marginal = marginal / (NUMBERS_PER_DRAW * len(arr)) if len(arr) else marginal
    denom = np.outer(p_marginal, p_marginal)
    with np.errstate(divide="ignore", invalid="ignore"):
        mi = np.where((p_joint > 0) & (denom > 0), p_joint * np.log2(p_joint / denom), 0.0)
    np.fill_diagonal(mi, 0.0)
    return {
        "mutual_information": mi,
        "cooccurrence": cooccurrence,
        "marginal_probabilities": p_marginal,
    }


def find_quantum_correlated_numbers(target_numbers, entanglement_data, n=2):
    """Números (00-45) con mayor información mutua acumulada con el conjunto objetivo.

    Corrección v1.5.0: antes se recorría 1-45 y el 00 nunca podía elegirse.
    Desempate explícito por número ascendente.
    """
    mutual_info = entanglement_data["mutual_information"]
    targets = list(target_numbers)
    if not targets:
        return []
    scores = mutual_info[targets].sum(axis=0) if targets else np.zeros(UNIVERSE_SIZE)
    scores = scores.astype(float)
    scores[targets] = -np.inf
    return [x for x in rank_numbers(scores) if x not in targets][:n]
