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
from collections import Counter
from itertools import combinations


class QuantumInspiredOptimizer:
    def __init__(self, df_tradicional):
        self.df = df_tradicional
        self.numbers = list(range(46))
        self.amplitude_matrix = None
        self.entanglement_matrix = None

    def calculate_quantum_amplitudes(self):
        """Calcula amplitudes cuánticas basadas en frecuencia y recencia."""
        all_numbers = []
        for _, row in self.df.iterrows():
            for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
                all_numbers.append(int(row[col]))

        counter = Counter(all_numbers)
        max_freq = max(counter.values()) if counter else 1
        frequency_amplitude = np.array(
            [counter.get(i, 0) / max_freq for i in self.numbers]
        )

        last_appearance = {}
        for idx, row in self.df.iterrows():
            for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
                num = int(row[col])
                last_appearance[num] = idx

        max_idx = len(self.df) - 1
        recency_amplitude = np.array(
            [(max_idx - last_appearance.get(i, 0)) / max_idx for i in self.numbers]
        )

        self.amplitude_matrix = 0.7 * frequency_amplitude + 0.3 * recency_amplitude
        return self.amplitude_matrix

    def calculate_quantum_entanglement(self):
        """Calcula matriz de entrelazamiento cuántico estadístico."""
        if self.amplitude_matrix is None:
            self.calculate_quantum_amplitudes()

        entanglement = np.zeros((46, 46))

        for _, row in self.df.iterrows():
            numbers = [int(row[f"n{i+1}"]) for i in range(6)]
            for i, j in combinations(numbers, 2):
                entanglement[i][j] += (
                    self.amplitude_matrix[i] * self.amplitude_matrix[j]
                )
                entanglement[j][i] = entanglement[i][j]

        max_val = np.max(entanglement)
        if max_val > 0:
            self.entanglement_matrix = entanglement / max_val
        else:
            self.entanglement_matrix = entanglement

        return self.entanglement_matrix

    def generate_quantum_superposition(self, n_samples=1000):
        """Genera una superposición cuántica de combinaciones posibles."""
        if self.amplitude_matrix is None:
            self.calculate_quantum_amplitudes()
        if self.entanglement_matrix is None:
            self.calculate_quantum_entanglement()

        combinations_with_amplitude = []

        for _ in range(n_samples):
            weights = self.amplitude_matrix.copy()
            selected = []

            for _ in range(6):
                if selected:
                    for num in selected:
                        weights += self.entanglement_matrix[num] * 0.3
                    weights[selected] = 0

                weights = np.maximum(weights, 0)
                if np.sum(weights) == 0:
                    weights = np.ones_like(weights)
                weights = weights / np.sum(weights)

                choice = np.random.choice(self.numbers, p=weights)
                selected.append(int(choice))

            combo_amplitude = np.mean([self.amplitude_matrix[num] for num in selected])
            combinations_with_amplitude.append((selected, combo_amplitude))

        return combinations_with_amplitude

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


def optimize_tradicional_quantum(df_tradicional, n=6):
    """Optimización cuántica-híbrida para Tradicional."""
    optimizer = QuantumInspiredOptimizer(df_tradicional)
    superposition = optimizer.generate_quantum_superposition(n_samples=2000)
    best_combination = optimizer.quantum_wave_collapse(superposition, top_k=15)
    return [int(num) for num in best_combination[:n]]
