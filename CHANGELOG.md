# Registro de cambios

Todos los cambios notables de este proyecto se documentan en este archivo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/),
versionado según [SemVer](https://semver.org/lang/es/).

## [1.5.0] - 2026-11-30

Transformación basada en la auditoría del 30/11/2026. Cambia resultados: el
sistema ahora decide con evidencia estadística y la mayoría de las métricas
anteriores estaban mal definidas.

### Datos
- **Dataset sintético retirado.** El CSV de la v1.4 tenía 36 sorteos de 2024 que no eran reales (comprobado contra el sorteo oficial 3174) y una fila con un número repetido. Archivado en `data/archive/`.
- El repositorio trae los concursos 3405–3430 verificados contra el extracto oficial; `herramientas/construir_dataset.py` y `actualizar_datos.ps1` construyen el histórico 2012–2026 con validación, comparación oficial, procedencia por fila y hashes.
- `validate_dataset()` revisa todas las modalidades y filas y devuelve un reporte (antes se validaba solo Tradicional y se abortaba al primer error).
- `data_updater`: agrega la columna `concurso`, informa conflictos en vez de pisarlos y no accede si no puede leer robots.txt.

### Reglas
- Nuevo motor reglamentario `src/rules` (universo, modalidades, premios, Siempre Sale, Premio Extra, probabilidades exactas, reglas pendientes marcadas). Las constantes del juego ya no se repiten en 11 módulos.

### Estadística y decisión
- **Entropía constante corregida:** valía ln(10) = 2,303 siempre y forzaba INVALID en el 100 % de las corridas. Ahora es la entropía de Shannon normalizada.
- **Estabilidad:** ventanas disjuntas (antes anidadas y con autocomparación) y p-valor contra historiales simulados al azar.
- **Deriva:** prueba de permutación; el umbral fijo anterior daba "deriva" ~100 % de las veces con datos aleatorios.
- **Decisión:** VALID exige persistencia significativa y backtest fuera de muestra significativo.
- **Backtest:** prueba exacta de la media de aciertos (antes binomial ≥3 aciertos, sin potencia), Holm, IC 95 %, errores de estrategia registrados, CLI por modalidad y últimos N sorteos, ~5x más rápido.

### Modelos
- Recencia medida en sorteos (no días) e incluye números nunca vistos; desempates explícitos en todos los rankings.
- Optimizador agresivo sin relleno 0, 1, 2; optimizador cuántico con semilla y vectorizado.
- Corrige la colisión 00/45 en `predictive_analysis` y la exclusión del 00 en `statistical_entanglement` (el universo es 00–45, art. 20).

### Ingeniería
- `final_runner.py` con `--no-interactivo`, `--dashboard`, `--actualizar`, `--csv`, `--config`.
- Tests: 4 rojos heredados reemplazados por tests con implementación de referencia; nuevos tests de reglas, calibración estadística, no-fuga y pipeline completo.
- CI en Ubuntu y Windows con Python 3.11–3.13. Salidas generadas fuera del control de versiones.
- README reescrito; se retiran afirmaciones de cumplimiento normativo sin respaldo en el código.

## [1.4.0] - 2026-09-04

Plan de robustez de ingeniería en 4 fases (estabilizar lo existente, CI
básico, backlog de bugs documentado, robustez operativa), ejecutado un paso
a la vez con confirmación explícita entre fases. No toca la doctrina del
sistema (separación señal/decisión, advertencia sobre el azar) -- solo
ingeniería.

### FASE 0 -- Estabilizar lo que ya existe

- **Auditoría preventiva de `calculate_ensemble_scores`**: `sort_values`
  sin clave secundaria dejaba el desempate entre `ensemble_score`s
  empatados librado a quicksort (no estable, sin garantía entre versiones
  de pandas/numpy) combinado con el orden de inserción incidental del dict
  de scores. Se agregó `numero` ascendente como criterio de desempate
  explícito. Test de regresión que fuerza un empate real (los tres pesos en
  0.0) y verifica el orden -- antes de este fix, fallaba con parámetros
  asimétricos elegidos para que la inserción no saliera ascendente por
  casualidad.
- **Pesos default del ensamble unificados**: el fallback hardcodeado en
  `_resolve_ensemble_config` (`{'frequency': 0.4, 'recency': 0.3,
  'cooccurrence': 0.3}`) estaba desincronizado de
  `config/system_config.yaml` (`{0.4, 0.4, 0.2}`, fuente de verdad única
  desde la doctrina v1.1.0). Como este fallback es exactamente lo que usa
  el modo `EMERGENCIA_SIN_CONFIG` de `final_runner.py` cuando el YAML falta
  o está corrupto, el sistema degradaba en silencio a pesos distintos de
  los de operación normal. El fallback ahora refleja el YAML exactamente.
- **Dependencias fijadas**: `requirements.txt` pasó de rangos abiertos
  (`pandas>=2.0`, etc.) a versiones exactas (`pandas==3.0.5`,
  `numpy==2.4.6`, `scikit-learn==1.9.0`, entre otras) para reproducibilidad
  entre máquinas.
- **Verificación**: `pytest tests/ -v` -- 197 tests, todos verdes, antes y
  después de cada cambio de esta fase.

### FASE 1 -- CI básico

- **GitHub Actions**: workflow `.github/workflows/tests.yml` con dos jobs
  en paralelo -- `pytest` (corre la suite completa en push/PR) y `lint`
  (`ruff check` + `ruff format --check`).
- **ruff** agregado como herramienta de lint/format (`pyproject.toml`,
  rule set inicial E/F/W/B, `E501` ignorado a propósito). Pasada de
  formateo sobre 46 archivos: comillas normalizadas, whitespace e imports
  sin usar limpiados (213 correcciones mecánicas, sin cambio de
  comportamiento), y 14 hallazgos de `bugbear` revisados uno por uno y
  corregidos deliberadamente (`zip(..., strict=True)` donde la igualdad de
  longitud está garantizada por construcción, `raise ... from e` para
  preservar tracebacks, variables sin usar).
- **Verificación**: `pytest tests/ -v` -- 197 tests, todos verdes, antes y
  después de la pasada de formateo y de cada corrección de bugbear.
  `ruff check .` y `ruff format --check .` limpios.

### FASE 2 -- Backlog ya documentado

Los 7 bugs listados en "Conocido, no resuelto" de la 1.2.0 ya se habían
corregido en la 1.3.0 (ver esa sección más abajo), con test de regresión
para cada uno siguiendo el mismo patrón (test que primero documenta el bug,
después el fix), empezando por `probabilistic_filter.window_frequencies`
como se pidió. Sin trabajo adicional en esta fase.

### FASE 3 -- Robustez operativa

- **Escritura atómica de `decision_memory.json`**: `DecisionMemory._save_memory`
  sobreescribía el archivo directamente (`open(path, "w")` trunca de
  inmediato); si `json.dump` fallaba a mitad de camino (proceso matado,
  disco lleno), el archivo quedaba truncado/corrupto, perdiendo todo el
  historial de decisiones. Ahora escribe a un archivo temporal en el mismo
  directorio y usa `os.replace()` (atómico a nivel de sistema operativo):
  o el archivo viejo completo sigue ahí, o el nuevo completo lo reemplaza.
  `_ensure_storage` reutiliza el mismo helper en vez de duplicar la lógica.
- **Verificación**: `pytest tests/ -v` -- 199 tests, todos verdes. Dos tests
  nuevos: uno confirma que no queda un archivo temporal huérfano tras una
  escritura exitosa, otro fuerza un fallo a mitad de `json.dump` y confirma
  que el archivo original queda intacto (antes de este fix, fallaba: el
  archivo quedaba vacío).
- **Fuera de alcance de esta fase** (mencionado, no implementado): el mismo
  patrón de sobreescritura directa existe en `data_updater.py` al guardar
  el CSV histórico (`updated_df.to_csv(csv_path, index=False)`), un archivo
  igual de crítico. Queda como candidato para un futuro pedido explícito.

### Revisado (Reviewed)

- `/code-review` sobre el diff completo del plan de robustez (FASE 0-3)
  antes de comitear, según la convención ya establecida en la 1.2.0/1.3.0.
  No encontró bugs que rompan ninguno de los fixes; 9 hallazgos de
  calidad/robustez/eficiencia. 4 se corrigieron: `_save_memory` dejaba que
  `tempfile.mkstemp()` fijara el archivo final en modo 0o600 (angostando
  permisos en cada escritura, ya que `os.replace()` conserva el modo del
  temporal) -- ahora preserva el modo que ya tenía el archivo; la limpieza
  del temporal tras un fallo de escritura descartaba `OSError` en silencio
  -- ahora loggea un warning; `plot_modalidad_comparison` zippeaba
  `modalidades` contra una copia literal idéntica de sí misma (`mod_name`
  y `mod_key` siempre el mismo valor) -- simplificado a una sola variable;
  el job de lint de CI instalaba todo `requirements.txt` (~150MB de
  pandas/numpy/scipy) para correr una herramienta autocontenida -- ahora
  instala solo `ruff`. Se refutó una sospecha (un finder marcó las 10
  versiones fijadas de `requirements.txt` como potencialmente rotas; se
  verificaron una por una contra PyPI en vivo y se confirmó instalación
  limpia + suite verde). 4 se dejaron pendientes, documentados en vez de
  corregidos en silencio: la escritura atómica no cierra la carrera de
  lectura-modificación-escritura entre llamadas concurrentes a
  `record_decision()` (dos procesos overlapping pueden pisarse una entrada
  -- preexistente, no introducido por este diff, y requeriría locking, fuera
  de lo pedido); no se extrajo un helper compartido de escritura atómica
  para reusar cuando se corrija el mismo patrón en `data_updater.py` (
  abstracción prematura para un solo call site hoy); `requirements.txt`
  solo fija dependencias directas, no transitivas (pillow, fonttools,
  joblib, etc. -- decisión ya tomada en FASE 0, sin adoptar pip-tools/lock
  file completo); `analyze_ensemble_composition` sigue recalculando
  frecuencia/recencia/co-ocurrencia dos veces -- mismo hallazgo ya evaluado
  y diferido en la revisión de la 1.3.0, no agravado por este diff.

### Chore

- `data/memory/decision_memory.json` deja de trackearse en git: es estado
  de runtime (log de decisiones de cada corrida real), no código ni
  dataset fuente -- cada entorno acumula el suyo. Agregado a `.gitignore`
  y sacado del tracking con `git rm --cached` (el archivo sigue en disco).
  `data/raw/quini6_historico.csv` se deja fuera de este cambio a propósito:
  es el dataset fuente del proyecto, no un artefacto generado -- sacarlo
  del tracking cambiaría qué trae el repo al clonarlo, una decisión más
  grande que no se tomó acá.

### FASE 4 -- Empaquetado y reproducibilidad

- **`pyproject.toml`**: metadata del proyecto (nombre, versión, descripción,
  licencia MIT), dependencias migradas de `requirements.txt` con las
  versiones fijadas en FASE 0 -- separadas en runtime y `dev` extra
  (`pytest`, `ruff`), distinción que un `requirements.txt` plano no
  permitía. Entry points para los cuatro puntos de entrada reales
  (`quini6-run`, `quini6-backtest`, `quini6-update-data`, `quini6-check`,
  cada uno `module:main`); el uso directo (`python final_runner.py`, etc.)
  sigue funcionando igual.
- **`requirements.txt` como capa de compatibilidad**: pasa a ser una sola
  línea (`-e .[dev]`) que instala vía `pyproject.toml`, en vez de duplicar
  versiones en dos archivos -- exactamente el riesgo de reproducibilidad
  que FASE 0 corrigió. Alternativa a eliminarlo del todo, elegida para no
  romper el flujo `pip install -r requirements.txt` que ya conocía
  cualquiera con el repo clonado antes de esta versión.
- **README actualizado**: sección de instalación con ambas formas
  (`pip install -e .[dev]` y el alias de compatibilidad), requisito de
  Python corregido de "3.10 o superior" (nunca verificado) a "3.11 o
  superior" (la versión con la que corre toda la suite), árbol de
  estructura con `pyproject.toml`, conteo de tests actualizado (194 -> 202,
  drift menor detectado de paso).
- **`.gitignore`**: `*.egg-info/` (metadata que `pip install -e .` regenera
  sola en el root del repo).
- **Verificación de instalación limpia**: venv nuevo, `pip install -e .`,
  `pytest tests/ -v` -- 202 passed, 0 failed. Entry points confirmados
  (`quini6-run.exe`, `quini6-backtest.exe`, `quini6-update-data.exe`,
  `quini6-check.exe` generados correctamente en `Scripts/`).
  Nota operativa: la primera verificación falló por espacio en disco
  agotado en la máquina de desarrollo (no relacionado con el código); se
  liberaron ~13 GB purgando el caché de pip y se reintentó con éxito.

### Revisado (Reviewed) -- ronda 2, sobre FASE 4

- `/code-review` sobre `origin/main..HEAD` (el chore de gitignore + FASE 4
  completa) antes de pushear. 4 hallazgos, los 4 reales y corregidos:
  faltaban `__init__.py` en `src/analysis`, `src/models`, `src/reporting`
  -- el finder clásico de setuptools los excluía de cualquier build real
  (no de `pip install -e .`, que apunta directo al árbol fuente sin pasar
  por discovery); verificado con `setuptools.discovery.PackageFinder` y
  con un build real (`python -m build --wheel`) antes y después del fix.
  `build-system.requires` sin techo superior resolvería hoy setuptools
  84.x en un entorno nuevo, y setuptools >=77 deprecó
  `license = {file=...}` -- acotado a `>=68,<80` con comentario. La guía
  de cómo bumpear una versión fijada estaba duplicada entre
  `requirements.txt` y el CHANGELOG -- consolidada junto a
  `[project.dependencies]` en `pyproject.toml`, única fuente. Quedó un
  directorio `build/` real en el repo de la verificación de FASE 4 --
  agregado a `.gitignore` junto con `/dist/`.

## [1.3.0] - 2026-09-04

Corrige los 7 bugs documentados como "Conocido, no resuelto" en la 1.2.0
(comentario `# BUG SOSPECHADO` en el test correspondiente), cerrando la
separación deliberada entre "agregar cobertura" (1.2.0) y "arreglar lo que la
cobertura encontró" (esta versión). Cada corrección invierte primero la
aserción del test que documentaba el bug (rojo contra el código viejo) y
después corrige la implementación (verde), siguiendo el mismo patrón que ya
usaron los fixes de la 1.1.0 y los 2 bugs corregidos dentro de la propia
1.2.0.

### Corregido (Fixed)

- `src/analysis/drift_detector.py::detect_drift_between_periods` solo
  comparaba la forma agregada del histograma de frecuencias
  (media/std/skew/kurtosis) entre dos periodos, nunca qué números concretos
  estaban calientes. Un desplazamiento completo de qué números salen (ej.
  periodo 1 solo 1-15, periodo 2 solo 31-45) no cambiaba la forma del
  histograma y pasaba inadvertido, mientras que
  `stability_monitor.detect_structural_breaks` sí lo detectaba con el mismo
  dataset. Se agregó `number_level_shift` (distancia de variación total entre
  las distribuciones de frecuencia por número de cada periodo) como señal
  complementaria; `drift_detected`/`confidence` ahora combinan ambas señales.
  Tests de regresión en `tests/test_drift_detector.py`.
- `src/models/recency_model.py::calculate_recency_scores` degeneraba a
  puntaje cero para todos los números en `decay_factor=1.0`, un valor límite
  que el propio docstring declara válido (1.0 ** dias_sin_salir == 1 siempre,
  perdiendo toda la señal). Ese límite ahora usa `dias_sin_salir` directamente
  como score crudo antes de normalizar, preservando el orden de recencia.
  Test de regresión en `tests/test_recency_model.py`.
- `src/models/statistical_entanglement.py::find_quantum_correlated_numbers`
  podía devolver `0` (nunca un número válido del Quini 6, que usa 1-45) como
  relleno de empate cuando se pedían más resultados que números con
  correlación real, porque el candidato iteraba `range(46)`. Corregido a
  `range(1, 46)`. Test de regresión en `tests/test_statistical_entanglement.py`.
- `src/models/cooccurrence_model.py::get_top_cooccurring_numbers` devolvía
  lista vacía en vez de completar con los números más frecuentes cuando no
  había `target_number` y `min_support` filtraba todas las reglas -- el
  fallback ya existía para la rama con `target_number` pero no para esta.
  Extraído a un helper compartido (`_backfill_with_frequent_numbers`) usado
  por ambas ramas. Test de regresión en `tests/test_cooccurrence_model.py`.
- `src/models/ensemble_model.py::analyze_ensemble_composition` hardcodeaba
  `n=10` al listar los modelos individuales para auditoría, ignorando los
  `parameters` (n) del config, mientras que el ensamble total (`ensemble_top`)
  sí los respetaba vía `calculate_ensemble_scores` -- el desglose de auditoría
  podía no corresponder a lo realmente combinado. Ahora lee `model_params` del
  config con el mismo default (n=20 por modelo) que `calculate_ensemble_scores`.
  Test de regresión en `tests/test_ensemble_model.py`.
- `src/probabilistic_filter.py::window_frequencies` no validaba `window<=0`:
  con `window=0`, `freq.sum()` daba 0 y la división producía `0/0`, dejando
  `probabilidad_window` en `NaN` silenciosamente (con `RuntimeWarning`) en vez
  de un error explícito. Ahora rechaza `window<=0` con `ValueError` explícito.
  Test de regresión en `tests/test_probabilistic_filter.py`.
- `src/reporting/dashboard.py::Quini6Dashboard.generate_complete_dashboard`
  aceptaba y documentaba un parámetro `drift_results` que el cuerpo del método
  nunca leía ni usaba -- ni el único llamador real (`final_runner.py`) se lo
  pasaba nunca. Mismo patrón de parámetro muerto que `model_contributions`, ya
  eliminado en la 1.1.0: se quita el parámetro de la firma en vez de dejarlo
  aceptar y descartar cualquier valor en silencio. Test de regresión en
  `tests/test_dashboard.py`.

### Revisado (Reviewed)

- `/code-review` sobre el diff completo de la 1.3.0 antes de comitear, según
  lo acordado para este trabajo. No encontró bugs que rompan la corrección de
  los 7 fixes; encontró 7 hallazgos de calidad/eficiencia/cobertura de test.
  3 se corrigieron: duplicación exacta de `weights`/`model_params` entre
  `calculate_ensemble_scores` y `analyze_ensemble_composition` (extraída a
  `_resolve_ensemble_config`), fórmula de `confidence` en
  `detect_drift_between_periods` innecesariamente enrevesada
  (`max(min(a/s,1),min(b/s,1))` → `min(max(a,b)/s,1)`, equivalentes), y un
  test nuevo de `analyze_ensemble_composition` que solo verificaba longitudes
  de lista sin probar que `decay_factor`/`min_support` realmente se
  propagaran (ahora compara contra `get_top_recency_numbers`/
  `generate_cooccurrence_recommendation` llamadas directamente con esos
  valores). 1 hallazgo se investigó y se refutó: un finder marcó el default
  n=20 de `analyze_ensemble_composition` sin config como "cambio de
  comportamiento silencioso", pero `calculate_ensemble_scores` (sin tocar en
  este diff) ya usaba n=20 en ese mismo caso -- el fix alinea la auditoría
  con el cálculo real, no es un bug nuevo. 3 se evaluaron y se dejaron
  pendientes, documentados aquí en vez de corregirse en silencio:
  `_total_variation_distance` devuelve 0.0 (no señal, no máximo) cuando
  `split_ratio` deja un periodo vacío (0.0 o 1.0) -- mismo patrón de
  degradación que ya usa el resto de la función para evitar división por
  cero, y ningún llamador real pasa un `split_ratio` distinto del default
  0.5, así que se acepta como riesgo conocido en vez de agregar manejo
  especial sin caso de uso; `analyze_ensemble_composition` sigue calculando
  frecuencia/recencia/co-ocurrencia dos veces (una directa, otra dentro de
  `get_ensemble_recommendation`) porque `calculate_ensemble_scores` no expone
  las listas intermedias -- duplicación de trabajo preexistente, no agravada
  por este fix, que requeriría cambiar el contrato de retorno de
  `calculate_ensemble_scores` para resolverse; el rango válido de Quini 6
  (1-45) sigue hardcodeado en varios módulos sin una constante compartida --
  se propone como tarea aparte, no como parte de este fix puntual.

## [1.2.0] - 2026-08-21

Cierra la mayoría de los pendientes de cobertura de tests dejados abiertos en
la 1.1.0: agrega 128 tests de caracterización nuevos sobre 14 módulos que no
tenían ninguno, y corrige el drift de documentación del README. De los 9
bugs reales que aparecieron al escribir esos tests, todos se documentaron
primero (test que afirma el comportamiento observado + comentario `# BUG
SOSPECHADO`), separando deliberadamente "agregar cobertura" de "arreglar lo
que la cobertura encuentra". Dos de los 9 ya se corrigieron: el descarte
silencioso de historial en `DecisionMemory` (commit `458ae89`, parte de una
auditoría de doctrina aparte) y el chequeo de verdad en
`generate_decision_report` que confundía una selección vacía con una
abstención real (corregido directamente en esta versión, ver más abajo).
Los 7 restantes quedan pendientes, documentados como Known issues.

### Agregado (Added)

- 128 tests nuevos, suite completa ahora en 190 tests (todos verdes):
  `tests/test_stability_monitor.py` (12), `tests/test_drift_detector.py` (8),
  `tests/test_decision_memory.py` (14), `tests/test_decision_report.py` (12),
  `tests/test_ensemble_model.py` (9), `tests/test_cooccurrence_model.py` (10),
  `tests/test_frequency_model.py` (7), `tests/test_recency_model.py` (9),
  `tests/test_statistical_entanglement.py` (12),
  `tests/test_predictive_analysis.py` (5),
  `tests/test_probabilistic_filter.py` (11), `tests/test_dashboard.py` (13),
  `tests/test_run_check.py` (2), y 4 tests nuevos apendeados a
  `tests/test_data_updater.py` cubriendo directamente `_fetch_html()`
  (reintentos, backoff y bloqueo por `robots.txt`, antes solo mockeada por
  completo en los tests de más alto nivel).

### Revisado (Reviewed)

- `/code-review` sobre el diff completo (solo tests + docs) antes de
  comitear, según lo acordado para esta versión. Encontró 10 problemas de
  calidad en los tests nuevos (ninguno en `src/`): un conteo de tests
  desactualizado en el README (decía 53, muy por detrás incluso de los 62
  ya existentes antes de esta versión), una aserción de reintentos que no
  verificaba el conteo real de llamadas, un nombre de test que contradecía
  lo que afirmaba, fuga de estado global de matplotlib/seaborn entre archivos
  de test sin
  teardown, y duplicación de datos sintéticos/helpers entre varios archivos
  (`FakeResponse`, el dataset de desplazamiento de números calientes,
  el builder de `stability_metrics`, el dict de comparación por
  modalidad -- este último se consolidó solo en 2 de los 3 archivos que lo
  duplicaban; el tercero, `test_decision_validity_and_doctrine.py`, se dejó
  sin tocar a propósito por tener una firma distinta y ser previo a esta
  sesión). 8 de los 10 se corrigieron; los 2 restantes (recomputar un
  cálculo barato varias veces, entrenar un RandomForest dos veces en un
  archivo de 2 tests) se evaluaron y se dejaron como están —
  microoptimización prematura sobre datos sintéticos de 10 filas, no un
  problema real hoy.

### Corregido (Fixed)

- Bloque de dependencias inline en el README, desactualizado desde la 1.1.0:
  ahora remite a `requirements.txt` en vez de listar una copia parcial y
  desincronizada de 3 paquetes.
- `src/decision_report.py::generate_decision_report` trataba una lista de
  selección vacía (`[]`) igual que una abstención real, porque tanto la
  línea "Selección aplicada" como el veredicto de "DECISIÓN FINAL" (y,
  desde el arreglo del hallazgo de doctrina de esta misma versión, la
  sección "COMBINACIÓN GENERADA") se decidían con un chequeo de verdad
  (`if exploration_result.get("selection")`) que trata `None` y `[]` como
  igual de "falsy" en Python. Si `selection=[]` llegara a darse junto a una
  acción que no es ABSTAIN, el informe diría "Acción: EXPLORE" en una línea
  y "abstención racional" en la siguiente -- una contradicción interna en
  el mismo informe. Cambiado a `exploration_result.get("selection") is not
  None`, que distingue "no hay selección porque hubo ABSTAIN" (el único
  caso donde `exploration_policy.py` pone `selection=None`) de "hay una
  selección, aunque sea vacía, porque no hubo ABSTAIN". Hoy este caso no se
  dispara en la práctica -- `exploration_policy.py` solo devuelve
  `selection=None` junto con `action="ABSTAIN"`, o una lista no vacía junto
  con cualquier otra acción -- pero la función ya no depende de esa
  garantía externa para reportar la doctrina correctamente. Test de
  regresión en `tests/test_decision_report.py`.

### Conocido, no resuelto en esta versión (Known issues)

Bugs reales encontrados al escribir los tests de esta versión, documentados
en el test correspondiente (comentario `# BUG SOSPECHADO`) pero **no**
corregidos — decisión explícita para esta versión, separar "agregar
cobertura" de "arreglar lo que la cobertura encuentra":

- `src/analysis/drift_detector.py::detect_drift_between_periods` solo compara
  la forma agregada del histograma de frecuencias (media/std/skew/kurtosis)
  entre dos períodos, nunca qué números específicos están calientes. Un
  desplazamiento completo de qué números salen (ej. período 1 solo números
  1-15, período 2 solo 31-45) no cambia la forma del histograma y pasa
  completamente inadvertido — mientras que `stability_monitor.detect_structural_breaks`
  sí detecta ese mismo caso correctamente.
- ✅ **CORREGIDO** (commit `458ae89`): `src/decision_memory.py::DecisionMemory._load_memory`
  descartaba en silencio todo el historial previo si el archivo de memoria
  existía pero tenía JSON corrupto o mal formado, perdiendo la trazabilidad
  que el módulo dice preservar. Ahora loggea un warning explícito y respalda
  el archivo original (`.corrupt.bak`) antes de continuar con memoria vacía.
- `src/models/recency_model.py::calculate_recency_scores` degenera a
  puntaje cero para todos los números en `decay_factor=1.0`, un valor límite
  que el propio docstring de la función declara válido.
- `src/models/statistical_entanglement.py::find_quantum_correlated_numbers`
  puede devolver `0` (nunca un número válido del Quini 6) como relleno de
  empate cuando se piden más resultados que números con correlación real.
- `src/models/cooccurrence_model.py::get_top_cooccurring_numbers` devuelve
  lista vacía en vez de hacer fallback a los números más frecuentes cuando
  no hay `target_number` y `min_support` filtra todas las reglas — el
  fallback sí existe para la rama con `target_number`, pero no para esta.
- `src/models/ensemble_model.py::analyze_ensemble_composition` hardcodea
  `n=10` al listar los modelos individuales para auditoría, ignorando el `n`
  configurado, mientras que el ensemble total (`ensemble_top`) sí lo
  respeta — el desglose de auditoría puede no corresponder al total que
  dice estar auditando.
- `src/probabilistic_filter.py::window_frequencies` no valida `window<=0`:
  con `window=0` produce una división por cero silenciosa (`0/0`), dejando
  `probabilidad_window` en `NaN` para todos los números en vez de validar o
  devolver cero.
- `src/reporting/dashboard.py::Quini6Dashboard.generate_complete_dashboard`
  acepta y documenta un parámetro `drift_results` que el cuerpo del método
  nunca lee ni usa — el mismo patrón de parámetro muerto que
  `model_contributions`, ya eliminado en la 1.1.0.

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

