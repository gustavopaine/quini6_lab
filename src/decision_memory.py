"""
decision_memory.py

Memoria doctrinaria del sistema de decisión.
Registra decisiones, políticas aplicadas y métricas clave.
NO aprende resultados.
Preserva trazabilidad y disciplina del proceso.
"""

import json
import logging
import os
import tempfile
from datetime import datetime

logger = logging.getLogger("quini6_lab.decision_memory")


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
            self._save_memory([])

    def _load_memory(self):
        try:
            with open(self.memory_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError as e:
            logger.warning(
                "Memoria doctrinaria '%s' tiene JSON corrupto (%s). Se respalda "
                "el archivo original antes de continuar con una memoria vacía "
                "-- el historial NO se pierde, queda en el respaldo.",
                self.memory_path,
                e,
            )
            self._backup_corrupt_memory_file()
            return []

        if not isinstance(data, list):
            logger.warning(
                "Memoria doctrinaria '%s' no tiene el formato esperado (lista "
                "de decisiones); encontrado %s. Se respalda el archivo "
                "original antes de continuar con una memoria vacía -- el "
                "contenido NO se pierde, queda en el respaldo.",
                self.memory_path,
                type(data).__name__,
            )
            self._backup_corrupt_memory_file()
            return []

        return data

    def _backup_corrupt_memory_file(self):
        """
        Preserva el archivo de memoria corrupto/mal formado renombrándolo
        (sufijo .corrupt.bak, o .corrupt.<timestamp>.bak si ya existe un
        respaldo previo) en vez de dejar que la próxima record_decision()
        lo sobreescriba en silencio con una sola entrada nueva.
        """
        backup_path = f"{self.memory_path}.corrupt.bak"
        if os.path.exists(backup_path):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{self.memory_path}.corrupt.{timestamp}.bak"

        try:
            os.replace(self.memory_path, backup_path)
            logger.warning("Respaldo del archivo corrupto guardado en '%s'.", backup_path)
        except OSError as e:
            logger.error(
                "No se pudo respaldar el archivo corrupto '%s' (%s) -- se "
                "sobreescribirá sin respaldo en la próxima record_decision().",
                self.memory_path,
                e,
            )

    def _save_memory(self, memory):
        """
        Escribe memory a self.memory_path de forma atómica: primero a un
        archivo temporal en el mismo directorio, después os.replace() sobre
        el archivo final. os.replace() es atómico a nivel de sistema
        operativo (POSIX y Windows), así que un fallo a mitad de camino
        (proceso matado, disco lleno) dentro de json.dump dejaba antes el
        archivo original truncado/corrupto -- ahora deja el archivo original
        intacto, porque el reemplazo nunca llega a ocurrir.
        """
        directory = os.path.dirname(self.memory_path) or "."
        fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".decision_memory_", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(memory, f, indent=4, ensure_ascii=False)
            # mkstemp crea el archivo temporal en modo 0o600 (siempre, sin
            # importar umask -- es su comportamiento de seguridad por
            # defecto). os.replace() conserva ese modo en el archivo final,
            # así que sin este chmod cada escritura iría angostando los
            # permisos de decision_memory.json hasta dejarlo solo-lectura
            # para el dueño, rompiendo a cualquier otro lector/proceso que
            # dependiera de los permisos que ya tenía (o los por defecto de
            # open(path, "w"), la primera vez que se crea).
            try:
                mode = os.stat(self.memory_path).st_mode & 0o777
            except FileNotFoundError:
                mode = 0o644
            os.chmod(tmp_path, mode)
            os.replace(tmp_path, self.memory_path)
        except BaseException:
            try:
                os.remove(tmp_path)
            except OSError as cleanup_error:
                logger.warning(
                    "No se pudo limpiar el archivo temporal '%s' tras un fallo "
                    "de escritura (%s). Puede quedar huérfano en el directorio.",
                    tmp_path,
                    cleanup_error,
                )
            raise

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
                    min(
                        item["overlap_with_base"]
                        for item in stability_metrics.get("window_sensitivity", [])
                    )
                    if isinstance(stability_metrics.get("window_sensitivity"), list)
                    and stability_metrics.get("window_sensitivity")
                    else None
                ),
            },
        }

        # Campos futuros (si los hubiera)
        if extra:
            entry["extra"] = extra

        memory.append(entry)
        self._save_memory(memory)
