# Archivo histórico (no activo)

`2025-12-27_registro_prototipo.jsonl` es el registro de la primera
decisión que el sistema dejó asentada, de una versión de prototipo
anterior a `src/decision_memory.py`. No lo escribe ni lo lee ningún
código actual — la memoria activa del sistema es
`data/memory/decision_memory.json` (vía `src/decision_memory.py`).

Se conserva acá, en vez de borrarlo, porque es un registro real (no
sintético) y el proyecto trata la trazabilidad como principio
doctrinario. Un segundo archivo con el mismo evento
(`memory/decision_history.json`) existía en un formato distinto pero
estaba corrupto (JSON truncado a mitad de escritura, sin poder
parsearse) y sin datos que este no tuviera ya completos: se eliminó.
