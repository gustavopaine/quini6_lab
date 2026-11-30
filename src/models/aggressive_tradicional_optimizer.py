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

Este módulo tenía también calculate_aggressive_confidence(), una
fórmula ad-hoc con un piso matemático de 0.5 (nunca bajaba de ahí) que
en la práctica siempre daba 1.0 con datos reales. Se quitó: la
confianza que usa el pipeline ahora es
decision_validity.calculate_stability_confidence(), derivada de las
mismas métricas de estabilidad que clasifican el criterio, no de una
heurística de conteos por optimizador.
"""

import numpy as np

from src.models._history import (
    cooccurrence_matrix,
    draws_array,
    draws_since_last_seen,
    frequency_counts,
    rank_numbers,
)
from src.rules import NUMBERS_PER_DRAW, UNIVERSE_SIZE


def optimize_tradicional_aggressive(df_tradicional, n=NUMBERS_PER_DRAW):
    """
    Heurística "2 frecuentes + 3 atrasados + 1 comodín por co-ocurrencia".

    Criterios explícitos y deterministas:
    - Frecuentes: los 2 de mayor frecuencia (empate: número menor).
    - Atrasados: entre los que no están en el top-5 de frecuencia y llevan más
      del 30 % del historial sin salir (medido en sorteos; los nunca vistos
      cuentan como el máximo), los 3 más atrasados (empate: número menor).
    - Comodín: el número con mayor co-ocurrencia acumulada con los anteriores.
    - Si faltan números, se completa por ranking de frecuencia (antes se
      completaba con 0, 1, 2..., lo que sesgaba hacia números bajos).

    El backtest walk-forward no muestra ventaja de esta heurística frente al azar.
    """
    arr = draws_array(df_tradicional)
    counts = frequency_counts(arr)
    freq_rank = rank_numbers(counts.astype(float))
    hot = freq_rank[:2]
    since = draws_since_last_seen(arr)
    excluded = set(freq_rank[:5])
    threshold = len(arr) * 0.3
    cold_pool = np.array(
        [
            since[x] if (x not in excluded and since[x] > threshold) else -1
            for x in range(UNIVERSE_SIZE)
        ]
    )
    cold = [x for x in rank_numbers(cold_pool.astype(float)) if cold_pool[x] >= 0][:3]

    combination = list(dict.fromkeys(hot + cold))
    co = cooccurrence_matrix(arr)
    if combination:
        wild = co[combination].sum(axis=0).astype(float)
        wild[combination] = -1
        best = rank_numbers(wild)[0]
        if wild[best] >= 0:
            combination.append(best)
    for x in freq_rank:
        if len(combination) >= n:
            break
        if x not in combination:
            combination.append(x)
    return [int(x) for x in combination[:n]]
