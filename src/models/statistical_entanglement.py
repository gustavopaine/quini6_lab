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
from collections import defaultdict


def calculate_statistical_entanglement(df):
    """Calcula medidas de entrelazamiento estadístico entre todos los pares de números."""
    cooccurrence = np.zeros((46, 46))
    marginal = np.zeros(46)

    for _, row in df.iterrows():
        numbers = [int(row[f"n{i + 1}"]) for i in range(6)]
        for num in numbers:
            marginal[num] += 1
        for i in range(len(numbers)):
            for j in range(i + 1, len(numbers)):
                cooccurrence[numbers[i]][numbers[j]] += 1
                cooccurrence[numbers[j]][numbers[i]] += 1

    total_pairs = np.sum(cooccurrence) / 2
    p_joint = cooccurrence / (2 * total_pairs) if total_pairs > 0 else cooccurrence
    p_marginal = marginal / (6 * len(df)) if len(df) > 0 else marginal

    mutual_information = np.zeros((46, 46))
    for i in range(46):
        for j in range(46):
            if i != j and p_marginal[i] > 0 and p_marginal[j] > 0:
                if p_joint[i][j] > 0:
                    mutual_info = p_joint[i][j] * np.log2(
                        p_joint[i][j] / (p_marginal[i] * p_marginal[j])
                    )
                    mutual_information[i][j] = mutual_info

    return {
        "mutual_information": mutual_information,
        "cooccurrence": cooccurrence,
        "marginal_probabilities": p_marginal,
    }


def find_quantum_correlated_numbers(target_numbers, entanglement_data, n=2):
    """Encuentra números altamente correlacionados con un conjunto objetivo."""
    mutual_info = entanglement_data["mutual_information"]
    scores = defaultdict(float)

    for target in target_numbers:
        for num in range(1, 46):  # 1-45: rango válido de Quini 6, el índice 0 nunca se usa
            if num not in target_numbers:
                scores[num] += mutual_info[target][num]

    sorted_numbers = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [int(num) for num, score in sorted_numbers[:n]]
