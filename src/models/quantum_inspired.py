"""
quantum_inspired.py

⚠️  ACLARACIÓN TERMINOLÓGICA IMPORTANTE:

Este módulo usa vocabulario de física cuántica ("amplitud",
"entrelazamiento", "superposición") como METÁFORA para nombrar
técnicas de estadística clásica: normalización de frecuencia/recencia
en una "amplitud" (0 a 1), y una matriz de co-ocurrencia ponderada
llamada "entrelazamiento". No hay ningún proceso ni ventaja cuántica
real: todo el cálculo es álgebra lineal y estadística descriptiva
estándar sobre datos históricos clásicos.

Quini 6 es un sorteo mecánico e independiente sorteo a sorteo. Ninguna
técnica -- cuántica, clásica o de cualquier otro nombre -- puede
extraer información predictiva de datos pasados sobre un proceso sin
memoria. Ver `src/backtesting.py` para una evaluación honesta del
desempeño real de este módulo contra una selección aleatoria.
"""

import numpy as np

from src.models._history import (
    cooccurrence_matrix,
    draws_array,
    draws_since_last_seen,
    frequency_counts,
)


class QuantumInspiredOptimizer:
    def __init__(self, df_tradicional, seed=42):
        self.df = df_tradicional
        # Generador propio con semilla: antes se usaba np.random global y el
        # resultado (y el backtest) no era reproducible.
        self.rng = np.random.default_rng(seed)
        self.numbers = list(range(46))
        self.amplitude_matrix = None
        self.entanglement_matrix = None

    def calculate_quantum_amplitudes(self):
        """Ponderación 0.7 x frecuencia relativa + 0.3 x atraso relativo (en sorteos)."""
        arr = draws_array(self.df)
        counts = frequency_counts(arr)
        max_freq = counts.max() if counts.max() > 0 else 1
        frequency_amplitude = counts / max_freq
        n = max(len(arr) - 1, 1)
        recency_amplitude = np.minimum(draws_since_last_seen(arr), n) / n
        self.amplitude_matrix = 0.7 * frequency_amplitude + 0.3 * recency_amplitude
        return self.amplitude_matrix

    def calculate_quantum_entanglement(self):
        """Co-ocurrencia ponderada por amplitudes, normalizada a [0, 1]."""
        if self.amplitude_matrix is None:
            self.calculate_quantum_amplitudes()
        co = cooccurrence_matrix(draws_array(self.df)).astype(float)
        entanglement = co * np.outer(self.amplitude_matrix, self.amplitude_matrix)
        max_val = np.max(entanglement)
        self.entanglement_matrix = entanglement / max_val if max_val > 0 else entanglement
        return self.entanglement_matrix

    def generate_quantum_superposition(self, n_samples=1000):
        """Genera `n_samples` combinaciones por muestreo ponderado secuencial (vectorizado).

        Regla (idéntica a v1.4): en cada paso se suma 0,3 x la fila de
        co-ocurrencia ponderada de cada número ya elegido, se anulan los ya
        elegidos y se muestrea proporcional a los pesos.
        """
        if self.amplitude_matrix is None:
            self.calculate_quantum_amplitudes()
        if self.entanglement_matrix is None:
            self.calculate_quantum_entanglement()
        n_num = len(self.numbers)
        weights = np.tile(self.amplitude_matrix.astype(float), (n_samples, 1))
        selected = np.zeros((n_samples, 6), dtype=int)
        rows = np.arange(n_samples)
        for step in range(6):
            if step:
                weights += 0.3 * self.entanglement_matrix[selected[:, :step]].sum(axis=1)
                weights[rows[:, None], selected[:, :step]] = 0
            w = np.maximum(weights, 0)
            totals = w.sum(axis=1, keepdims=True)
            empty = totals[:, 0] == 0
            if empty.any():
                w[empty] = 1.0
                if step:
                    w[rows[empty][:, None], selected[empty, :step]] = 0
                totals = w.sum(axis=1, keepdims=True)
            cdf = np.cumsum(w / totals, axis=1)
            u = self.rng.random((n_samples, 1))
            selected[:, step] = np.minimum((cdf < u).sum(axis=1), n_num - 1)
        amps = self.amplitude_matrix[selected].mean(axis=1)
        return [(sel.tolist(), float(a)) for sel, a in zip(selected, amps, strict=False)]

    def quantum_wave_collapse(self, superposition, top_k=10):
        """Colapso de la onda cuántica: selecciona las mejores combinaciones."""
        sorted_superposition = sorted(superposition, key=lambda x: x[1], reverse=True)
        best_combinations = [combo for combo, amp in sorted_superposition[:top_k]]

        final_selection = []
        for combo in best_combinations:
            if not final_selection:
                final_selection.append(combo)
            else:
                is_diverse = True
                for existing in final_selection:
                    overlap = len(set(combo) & set(existing))
                    if overlap >= 4:
                        is_diverse = False
                        break
                if is_diverse:
                    final_selection.append(combo)
                    if len(final_selection) >= 3:
                        break

        return final_selection[0] if final_selection else sorted_superposition[0][0]


def optimize_tradicional_quantum(df_tradicional, n=6, seed=42):
    """Optimización "cuántica" (muestreo ponderado clásico) para Tradicional. Reproducible por semilla."""
    optimizer = QuantumInspiredOptimizer(df_tradicional, seed=seed)
    superposition = optimizer.generate_quantum_superposition(n_samples=2000)
    best_combination = optimizer.quantum_wave_collapse(superposition, top_k=15)
    return [int(num) for num in best_combination[:n]]
