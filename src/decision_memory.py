"""
decision_memory.py

Memoria doctrinaria del sistema de decisión.
Registra decisiones, políticas aplicadas y métricas clave.
NO aprende resultados.
Preserva trazabilidad y disciplina del proceso.
"""

import json
import os
from datetime import datetime


class DecisionMemory:
    def __init__(self, memory_path=None):
        """
        Inicializa la memoria del sistema.
        """
        self.memory_path = (
            memory_path
            if isinstance(memory_path, str) and memory_path.strip()
            else "data/memory/decision_memory.json"
        )

        self._ensure_storage()

    # --------------------------------------------------
    # Infraestructura de almacenamiento
    # --------------------------------------------------

    def _ensure_storage(self):
        directory = os.path.dirname(self.memory_path)
        if directory:
            os.makedirs(directory, exist_ok=True)

        if not os.path.exists(self.memory_path):
            with open(self.memory_path, "w", encoding="utf-8") as f:
                json.dump([], f, indent=4)

    def _load_memory(self):
        try:
            with open(self.memory_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save_memory(self, memory):
        with open(self.memory_path, "w", encoding="utf-8") as f:
            json.dump(memory, f, indent=4, ensure_ascii=False)

    # --------------------------------------------------
    # API pública
    # --------------------------------------------------

    def record_decision(
        self,
        criterion_state,
        stability_metrics,
        ensemble_numbers,
        exploration_numbers=None,
        policy=None,
        **extra,
    ):
        """
        Registra una decisión del sistema.

        Se admite 'policy' explícitamente y cualquier campo adicional
        sin romper compatibilidad futura.
        """
        memory = self._load_memory()

        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "criterion_state": criterion_state,
            "policy": policy,
            "ensemble_numbers": ensemble_numbers,
            "exploration_numbers": exploration_numbers,
            "stability_metrics": {
                "persistence_mean": stability_metrics.get("persistence_mean"),
                "entropy": stability_metrics.get("entropy"),
                "robustness": stability_metrics.get("robustness"),
                "window_overlap_min": (
                    min(item["overlap_with_base"] for item in stability_metrics.get("window_sensitivity", []))
                    if isinstance(stability_metrics.get("window_sensitivity"), list) and stability_metrics.get("window_sensitivity")
                    else None
                ),
            },
        }

        # Campos futuros (si los hubiera)
        if extra:
            entry["extra"] = extra

        memory.append(entry)
        self._save_memory(memory)