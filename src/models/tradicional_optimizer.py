"""
tradicional_optimizer.py

Optimizador cuántico-híbrido para maximizar aciertos en Tradicional.
"""

from collections import Counter
from src.models.quantum_inspired import optimize_tradicional_quantum
from src.models.statistical_entanglement import (
    calculate_statistical_entanglement,
    find_quantum_correlated_numbers,
)


def optimize_tradicional_hybrid(df_tradicional, n=6):
    """
    Optimización híbrida cuántica-clásica para Tradicional.
    """
    # Paso 1: Optimización cuántica base
    quantum_combination = optimize_tradicional_quantum(df_tradicional, n=n)

    # Paso 2: Análisis de entrelazamiento estadístico
    entanglement_data = calculate_statistical_entanglement(df_tradicional)

    # Paso 3: Refinamiento cuántico
    all_numbers = []
    for _, row in df_tradicional.iterrows():
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            all_numbers.append(int(row[col]))

    counter = Counter(all_numbers)
    quantum_scores = [(num, counter.get(num, 0)) for num in quantum_combination]
    quantum_scores.sort(key=lambda x: x[1], reverse=True)

    strong_numbers = [num for num, score in quantum_scores[:4]]
    weak_numbers = [num for num, score in quantum_scores[4:]]

    refined_combination = strong_numbers.copy()
    if weak_numbers:
        correlated = find_quantum_correlated_numbers(
            strong_numbers, entanglement_data, n=len(weak_numbers)
        )
        refined_combination.extend(correlated)
    else:
        correlated = find_quantum_correlated_numbers(
            strong_numbers, entanglement_data, n=2
        )
        refined_combination.extend(correlated[:2])

    # dict.fromkeys() en vez de set(): deduplica preservando el orden de
    # inserción (strong_numbers primero, correlated después). refined_
    # combination ya se arma sin duplicados, así que esto no cambia qué
    # números quedan -- pero un set() no garantiza orden, y revolvía la
    # prioridad real (fuertes primero, correlacionados después) que
    # decision_report.py presenta como "números priorizados" (mismo bug
    # que en aggressive_tradicional_optimizer.py).
    final_combination = list(dict.fromkeys(refined_combination))[:n]

    while len(final_combination) < n:
        for num, _ in counter.most_common():
            if num not in final_combination:
                final_combination.append(num)
                break

    # Convertir a int para evitar problemas con numpy types
    return [int(num) for num in final_combination[:n]]


def calculate_tradicional_confidence_quantum(df_tradicional, ensemble):
    """Calcula confianza cuántica para la combinación."""
    all_numbers = []
    for _, row in df_tradicional.iterrows():
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            all_numbers.append(int(row[col]))

    counter = Counter(all_numbers)
    total_draws = len(df_tradicional)

    avg_amplitude = sum(counter.get(num, 0) / total_draws for num in ensemble)
    unique_count = len(set(ensemble))
    coherence = unique_count / len(ensemble)

    confidence = min(avg_amplitude * 10 + coherence * 0.5, 1.0)
    return confidence
