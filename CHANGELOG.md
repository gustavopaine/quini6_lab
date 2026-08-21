# Registro de cambios

Todos los cambios notables de este proyecto se documentan en este archivo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/),
versionado según [SemVer](https://semver.org/lang/es/).

## [1.1.0] - 2026-08-21

Corrige tres bugs de doctrina/orden que afectaban la decisión real emitida
por el sistema, reemplaza las fórmulas de confianza ad-hoc (rotas) por una
basada en las mismas métricas de estabilidad que ya clasifican el criterio,
y elimina una cantidad significativa de código muerto y módulos legacy del
prototipo previo a la reescritura "Refuerzo técnico".

### Corregido (Fixed)

- **`exploration_policy.apply_exploration_policy()` escalaba WEAK_VALID a
  ACT**: la función solo distinguía el estado INVALID; para VALID o
  WEAK_VALID, si había `confidence` disponible (como ocurre siempre en el
  pipeline real), devolvía `EXPLOIT_AGGRESSIVE` sin respetar que
  `decision_doctrine.py` prohíbe explícitamente ACT en WEAK_VALID (solo
  permite EXPLORE). No era solo teórico: verificado contra el dataset real,
  WEAK_VALID terminaba en jugada completa en cada corrida, nunca en la
  exploración cautelosa que la doctrina manda. Ahora `decision_doctrine.py`
  determina siempre el tipo de acción permitido según el estado, y
  `confidence` solo modula la variante agresiva dentro de ese tipo.
- **Orden de prioridad perdido en `optimize_tradicional_aggressive()`**: la
  combinación se arma en orden intencional (2 calientes + 3 fríos
  emergentes + 1 wildcard), pero se deduplicaba con `list(set(...))`, que
  no conserva orden de inserción. El resultado final no cambiaba, pero el
  orden que `decision_report.py` presenta como "números priorizados" era
  arbitrario. Corregido con `dict.fromkeys(...)`.
- **El mismo bug de orden, en el optimizador cuántico-híbrido**
  (`tradicional_optimizer.py`): `list(set(refined_combination))`
  revolvía el orden intencional (strong_numbers primero, correlated
  después) antes de recortar a `n`. Afecta tanto al fallback de
  `final_runner.py` como a la estrategia evaluada en cada backtest.

### Cambiado (Changed)

- **Fórmulas de confianza ad-hoc reemplazadas por una basada en
  estabilidad**: `calculate_aggressive_confidence()` y
  `calculate_tradicional_confidence_quantum()` tenían un piso matemático
  fijo (+0.5) y, verificado empíricamente contra el dataset real en varios
  tamaños de historial, siempre devolvían exactamente 1.0 — el gradiente
  EXPLOIT_AGGRESSIVE / EXPLORE_AGGRESSIVE / ABSTAIN que `exploration_policy.py`
  aparentaba usar era matemáticamente inalcanzable. Se agregó
  `decision_validity.calculate_stability_confidence()`, que reutiliza las
  mismas 4 métricas y umbrales que ya clasifican VALID/WEAK_VALID/INVALID
  (razón valor/umbral, recortada a [0, 1], tomando el eslabón más débil) en
  vez de inventar una tercera heurística sin validar. Verificado: la
  confianza ahora varía con los datos reales (0.677, 0.677, 0.677, 0.500,
  0.677 en 5 tamaños de historial) en vez de valer siempre 1.0.
- **`config/system_config.yaml` es ahora la única fuente de verdad** de
  todos los parámetros del pipeline, incluidas las secciones
  `analysis.drift_detector` y `reporting.audit` que antes solo existían en
  el `DEFAULT_CONFIG` paralelo de `final_runner.py`. `DEFAULT_CONFIG` queda
  reducido al mínimo indispensable para no crashear si el YAML falta; el
  modo de emergencia se renombró a `EMERGENCIA_SIN_CONFIG` para que sea
  visible en el output cuando se activa.
- `decision_validity.py` refactorizado con un helper compartido
  (`_extract_stability_values`) para que `evaluate_decision_validity()` y
  `calculate_stability_confidence()` lean exactamente los mismos datos con
  el mismo criterio de "información insuficiente".

### Eliminado (Removed)

- **Señal ML y filtro probabilístico muertos en `final_runner.py`**: el
  pipeline entrenaba un `RandomForestClassifier` por posición y calculaba
  un filtro bayesiano en cada corrida, pero ninguno de los dos resultados
  llegaba a influir en la decisión final — se descartaban tras imprimir un
  mensaje de éxito. `evaluate_decision_validity()` recibía `ensemble_df` y
  `ml_prediction` sin usarlos nunca; firma reducida a lo que realmente usa.
  `predictive_analysis.py` y `probabilistic_filter.py` no se tocaron:
  siguen existiendo como herramientas independientes vía `run_check.py`.
- **Duplicado de `parse_combinacion()` en `final_runner.py`**: ahora se
  importa desde `src/draw_checker.py` en vez de mantener una copia casi
  idéntica en paralelo.
- **Parámetro `model_contributions` sin usar en `plot_ensemble_composition()`**:
  su único llamador (`generate_complete_dashboard()`) nunca se lo pasaba, y
  la única función que produce algo con ese nombre devuelve una forma
  incompatible (conteos, no listas) — nunca estuvieron realmente pensados
  para conectarse.
- **Módulos legacy del prototipo previo a "Refuerzo técnico"**, sin uso en
  el pipeline actual: `src/config.py`, `src/dataset_diagnostics.py`,
  `src/dataset_diagnostics_by_modalidad.py`, `src/derived_metrics.py`,
  `src/ensemble_decision.py`, `src/exploratory_analysis.py`,
  `src/full_analysis.py`, `src/metrics_analysis.py`,
  `src/stability_analysis.py`, y los stubs vacíos `src/evaluation.py`,
  `src/monte_carlo_simulation.py`, `src/probability_model.py`,
  `src/statistics.py`. El registro de decisión del prototipo
  (`memory/decision_history.json`) se archivó en
  `data/memory/archive/` en vez de borrarse, por trazabilidad.

### Datos (Data)

- Ingeridos sorteos nuevos hasta agosto de 2026 y acumuladas las entradas
  de `data/memory/decision_memory.json` generadas por corridas reales de
  verificación de `final_runner.py`.

### Documentación (Docs)

- Reescrito el árbol de estructura del proyecto en el README y
  sincronizado con el estado real del pipeline (pasos de
  `final_runner.py` tras sacar la señal ML/filtro probabilístico).

### Conocido, no resuelto en esta versión (Known issues)

- El bloque de dependencias inline en el README (`pandas>=2.0.0`,
  `scikit-learn>=1.3.0`, `numpy>=1.24.0`) está desactualizado respecto a
  `requirements.txt` real (10 paquetes; `scikit-learn>=1.4`, no `>=1.3.0`).
- Sin tests automatizados para: `src/analysis/stability_monitor.py`,
  `src/analysis/drift_detector.py`, `src/decision_memory.py`,
  `src/decision_report.py`, `src/models/ensemble_model.py`,
  `src/models/cooccurrence_model.py`, `src/models/frequency_model.py`,
  `src/models/recency_model.py`, `src/models/statistical_entanglement.py`,
  `src/predictive_analysis.py`, `src/probabilistic_filter.py`,
  `src/reporting/dashboard.py`, `run_check.py`, y la ruta de red real de
  `update_data.py` (solo se testea el camino sin red).

## [1.0.0] - 2026-07-21

Primera versión "oficial" documentada en el README: reescritura de
refuerzo técnico sobre el prototipo inicial (2026-06-17).

### Agregado (Added)

- Backtesting walk-forward honesto (`src/backtesting.py`,
  `run_backtest.py`) contra la distribución hipergeométrica exacta, con
  corrección de Bonferroni para comparación de múltiples estrategias.
- Diagnóstico estadístico riguroso del dataset (`src/statistical_diagnostics.py`):
  test chi-cuadrado de uniformidad, intervalos de confianza de Wilson.
- Actualizador automático de datos (`src/data_updater.py`, `update_data.py`)
  que respeta `robots.txt`.
- Suite de tests inicial (`tests/`).
- Doctrina explícita de decisión (`decision_doctrine.py`,
  `decision_validity.py`, `exploration_policy.py`) y memoria doctrinaria
  (`decision_memory.py`).

