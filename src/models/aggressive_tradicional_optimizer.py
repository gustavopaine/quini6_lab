"""
aggressive_tradicional_optimizer.py

⚠️  ADVERTENCIA DOCTRINARIA (leer antes de usar este módulo):

Este módulo combina números "calientes" (más frecuentes), "fríos
emergentes" (con mayor tiempo sin salir) y co-ocurrencia histórica en
una única combinación de 6 números. El nombre "agresivo" y el objetivo
declarado de "5-6 aciertos" son heredados del diseño original del
proyecto, pero es importante ser explícitos sobre lo que esta función
puede y no puede hacer:

- Quini 6 es un sorteo mecánico de bolillas: cada sorteo es un evento
  estadísticamente independiente de los anteriores.
- NINGUNA combinación de frecuencia, recencia o co-ocurrencia histórica
  cambia la probabilidad de acertar en el próximo sorteo. La
  probabilidad de que un número salga es la misma para todos los
  números en cada sorteo, sin importar su historial.
- El backtest walk-forward de `src/backtesting.py` es la forma correcta
  de verificar si esta (o cualquier) estrategia realmente supera a una
  selección aleatoria de forma estadísticamente significativa y
  sostenida en el tiempo, en vez de asumirlo por el nombre del módulo.

Esta función se mantiene como una forma más de generar una combinación
a partir de estadística descriptiva, al mismo nivel que "top frecuencia"
o "aleatoria" -- no como una técnica con ventaja demostrada.
"""

import numpy as np
from collections import Counter
from itertools import combinations


def optimize_tradicional_aggressive(df_tradicional, n=6):
    """
    Optimización agresiva para Tradicional.
    Estrategia: 2 caliente + 3 frío emergente + 1 wildcard
    """
    # 1. Extraer todos los números históricos
    all_numbers = []
    for _, row in df_tradicional.iterrows():
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            all_numbers.append(int(row[col]))

    counter = Counter(all_numbers)
    total_draws = len(df_tradicional)

    # 2. Identificar TOP 10 calientes
    hot_numbers = [num for num, _ in counter.most_common(10)]

    # 3. Identificar FRÍOS EMERGENTES (números que llevan mucho tiempo sin salir)
    last_appearance = {}
    for idx, row in df_tradicional.iterrows():
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            num = int(row[col])
            last_appearance[num] = idx

    max_idx = len(df_tradicional) - 1
    cold_candidates = []
    for num in range(46):
        if num not in hot_numbers[:5]:  # Excluir los más calientes
            days_since_last = max_idx - last_appearance.get(num, -100)
            if days_since_last > total_draws * 0.3:  # Más del 30% de sorteos sin salir
                cold_candidates.append((num, days_since_last))

    cold_candidates.sort(key=lambda x: x[1], reverse=True)
    cold_numbers = [num for num, _ in cold_candidates[:8]]

    # 4. Análisis de CO-OCURRENCIA AGRESIVO
    cooccur_matrix = np.zeros((46, 46))
    for _, row in df_tradicional.iterrows():
        numbers = [int(row[f"n{i+1}"]) for i in range(6)]
        for i, j in combinations(numbers, 2):
            cooccur_matrix[i][j] += 1
            cooccur_matrix[j][i] += 1

    # 5. Construir combinación AGRESIVA
    combination = []

    # 5a. 2 NÚMEROS CALIENTES (Top 5)
    combination.extend(hot_numbers[:2])

    # 5b. 3 NÚMEROS FRÍOS EMERGENTES
    combination.extend(cold_numbers[:3])

    # 5c. 1 WILDCARD (número con alta co-ocurrencia con los seleccionados)
    if len(combination) >= 2:
        wildcard_scores = Counter()
        for num in range(46):
            if num not in combination:
                score = 0
                for selected in combination:
                    score += cooccur_matrix[selected][num]
                wildcard_scores[num] = score

        if wildcard_scores:
            best_wildcard = wildcard_scores.most_common(1)[0][0]
            combination.append(best_wildcard)
        else:
            # Si no hay co-ocurrencia, tomar siguiente caliente
            for num in hot_numbers[2:]:
                if num not in combination:
                    combination.append(num)
                    break
    else:
        # Completar con calientes si no hay suficientes
        for num in hot_numbers[2:]:
            if len(combination) < 6 and num not in combination:
                combination.append(num)

    # 6. Asegurar longitud exacta y convertir a int
    # OJO: se deduplica con dict.fromkeys(), no con set(). combination ya
    # se construye sin duplicados (calientes, fríos y wildcard se eligen
    # explícitamente evitando solaparse), así que esto no cambia qué
    # números quedan -- pero un set() no garantiza el orden de inserción,
    # y por lo tanto revolvía la prioridad real (2 calientes + 3 fríos +
    # 1 wildcard) que decision_report.py presenta como "números
    # priorizados". dict.fromkeys() preserva ese orden.
    final_combination = list(dict.fromkeys(combination))[:6]
    while len(final_combination) < 6:
        for num in range(46):
            if num not in final_combination:
                final_combination.append(num)
                break

    return [int(num) for num in final_combination[:6]]


def calculate_aggressive_confidence(df_tradicional, ensemble):
    """
    Calcula confianza agresiva (más optimista).
    """
    all_numbers = []
    for _, row in df_tradicional.iterrows():
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            all_numbers.append(int(row[col]))

    counter = Counter(all_numbers)
    total_draws = len(df_tradicional)

    # Confianza basada en diversidad y cobertura
    hot_count = sum(1 for num in ensemble if counter.get(num, 0) > total_draws * 0.1)
    cold_count = sum(1 for num in ensemble if counter.get(num, 0) == 0)

    # Fórmula agresiva: recompensa la mezcla caliente/frío
    confidence = min((hot_count * 0.3 + cold_count * 0.2 + 0.5), 1.0)
    return confidence
