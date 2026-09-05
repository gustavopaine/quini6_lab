📊 Sistema de Decisión Bajo Incertidumbre – QUINI 6
Versión Oficial 1.4.0 – Septiembre 2026
Desarrollado por: Sargento IV Gustavo Eduardo PAINEF – Departamento I Personal
Normativa aplicable: OE JEMGE Nro 1060/10 (2015), ROP-11-06, PON Cdo DE 3

🎯 ¿Qué es este proyecto?
Este no es un predictor de sorteos.
Es un sistema racional de toma de decisiones bajo incertidumbre, diseñado para:

Analizar datos históricos del juego QUINI 6 (Argentina).
Evaluar la estabilidad estadística de patrones.
Aplicar una política explícita (EXPLORE, EXPLOIT, ABSTAIN) según el estado del criterio.
Registrar decisiones en una memoria doctrinaria.
Emitir informes con advertencia ética sobre el azar.
⚠️ Advertencia obligatoria:
El sistema NO predice resultados futuros. Solo administra información pasada para construir criterios racionales. El azar sigue siendo el componente dominante e irreductible del proceso.

🧠 Filosofía del Sistema
Principio
Explicación
Separación señal/decisión
Los modelos generan señales, pero no deciden.
Honestidad epistemológica
Nunca se afirma certeza donde hay azar.
Memoria sin aprendizaje
Se registra el estado decisional, no los resultados reales.
Doctrina explícita
Las reglas de comportamiento están escritas, no implícitas.
Exploración controlada
Cuando el criterio es débil, se actúa con cautela, no con aleatoriedad.
📁 Estructura del Proyecto

Puntos de entrada (se corren directamente con `python`):

```
quini6_lab/
├── final_runner.py         ← Orquestador principal: corre el pipeline de
│                              decisión completo (ver "Orquestador Central"
│                              más abajo para el detalle paso a paso)
├── run_backtest.py         ← Backtesting walk-forward + diagnóstico
│                              estadístico riguroso de todas las estrategias
├── run_check.py            ← Verificación rápida e independiente de
│                              data_loader + predictive_analysis +
│                              probabilistic_filter
├── update_data.py          ← Actualiza data/raw/quini6_historico.csv con
│                              sorteos nuevos (scraper que respeta robots.txt)
├── pyproject.toml          ← Fuente de verdad de dependencias, metadata y
│                              entry points (ver "Instalación" más abajo)
└── requirements.txt        ← Capa de compatibilidad: instala el proyecto
                               en modo editable vía pyproject.toml
```

Datos y configuración:

```
├── config/
│   └── system_config.yaml  ← Única fuente de verdad de los parámetros
│                              del sistema (pesos, umbrales, ventanas)
├── data/
│   ├── raw/quini6_historico.csv   ← Datos históricos de entrada
│   └── memory/
│       ├── decision_memory.json   ← Memoria doctrinaria activa (la
│       │                             escribe src/decision_memory.py)
│       └── archive/               ← Registros de versiones anteriores,
│                                     ya no activos (ver su propio README.md)
└── output/                 ← Auditorías, dashboards PNG y logs generados
                               (no se versionan salvo algunos ejemplos)
```

`src/` -- lo que usa el pipeline de `final_runner.py`:

```
├── src/
│   ├── data_loader.py            ← Carga y valida el CSV (6 números
│   │                                únicos, rango 0-45, fecha válida)
│   ├── decision_doctrine.py      ← Reglas de comportamiento por estado
│   │                                (VALID / WEAK_VALID / INVALID)
│   ├── decision_validity.py      ← Clasifica el estado del criterio a
│   │                                partir de las métricas de estabilidad
│   ├── exploration_policy.py     ← Aplica la política (ACT / EXPLORE /
│   │                                ABSTAIN) según la doctrina
│   ├── decision_report.py        ← Genera el informe final legible
│   ├── decision_memory.py        ← Registra cada decisión en
│   │                                data/memory/decision_memory.json
│   ├── draw_checker.py           ← Audita los conjuntos generados contra
│   │                                un sorteo real (retrospectivo, no predice)
│   ├── data_updater.py           ← Lógica de scraping que usa update_data.py
│   ├── logging_config.py         ← Logging centralizado (output/quini6_lab.log)
│   ├── backtesting.py            ← Motor de backtesting que usa run_backtest.py
│   ├── statistical_diagnostics.py ← Chi-cuadrado + intervalos de Wilson
│   │                                (usado por run_backtest.py)
│   │
│   ├── analysis/
│   │   ├── stability_monitor.py  ← Persistencia, robustez, entropía y
│   │   │                            sensibilidad a la ventana temporal
│   │   └── drift_detector.py     ← Detecta cambios de distribución entre periodos
│   │
│   ├── models/
│   │   ├── aggressive_tradicional_optimizer.py ← Combinación real que usa
│   │   │     final_runner.py (2 calientes + 3 fríos + 1 wildcard)
│   │   ├── tradicional_optimizer.py    ← Fallback si el anterior no está
│   │   │     disponible ("cuántico-híbrido"; ver aclaración terminológica)
│   │   ├── ensemble_model.py           ← Combina frecuencia+recencia+
│   │   │     co-ocurrencia (lo usa stability_monitor.py para medir estabilidad)
│   │   ├── frequency_model.py          ← Señal de números "calientes"
│   │   ├── recency_model.py            ← Señal de números "fríos"
│   │   ├── cooccurrence_model.py       ← Señal de asociaciones entre números
│   │   ├── quantum_inspired.py         ← Estadística clásica con vocabulario
│   │   │     metafórico de física cuántica (ver aclaración terminológica)
│   │   └── statistical_entanglement.py ← Correlación clásica entre pares de
│   │         números (mismo aviso que el archivo anterior)
│   │
│   └── reporting/
│       └── dashboard.py          ← Genera los PNG de output/dashboards/
```

`src/` -- herramientas independientes, **no** forman parte del pipeline de
`final_runner.py` (ver la nota en "Orquestador Central" más abajo sobre
por qué se sacaron del pipeline):

```
│   ├── predictive_analysis.py    ← Señal ML (RandomForest por posición) -- ver run_check.py
│   └── probabilistic_filter.py   ← Score bayesiano freq+recencia+co-ocurrencia -- ver run_check.py
```

Y `tests/` -- suite pytest (202 tests a la fecha de este documento).

🔧 Requisitos
Windows 10/11
Python 3.11 o superior (fijado en `pyproject.toml`; es la versión con la
que se verificó toda la suite de tests)
Visual Studio Code (recomendado)
PowerShell o CMD
📥 Instalación Paso a Paso (para principiantes)
1. Crear carpeta del proyecto
Abre PowerShell y ejecuta:
mkdir quini6_lab
cd quini6_lab
2. Crear entorno virtual (aisla dependencias)
3. python -m venv venv
.\venv\Scripts\Activate.ps1
Verás (venv) al inicio de la línea → estás dentro del entorno.

3. Instalar dependencias
Desde la v1.4.0, `pyproject.toml` es la fuente de verdad de dependencias
(`pandas`, `scikit-learn`, `numpy`, `scipy`, `matplotlib`, `seaborn`,
`pyyaml`, `requests`, `beautifulsoup4`, todas con versión fijada), metadata
del proyecto y los cuatro puntos de entrada (`final_runner.py`,
`run_backtest.py`, `update_data.py`, `run_check.py`). Dos formas
equivalentes de instalar, elegí una:

```powershell
# Opción A: instala el proyecto en modo editable + dependencias de
# desarrollo (pytest, ruff). Habilita además los comandos de consola
# quini6-run, quini6-backtest, quini6-update-data, quini6-check.
pip install -e .[dev]

# Opción B: la misma instalación de arriba, por compatibilidad con el
# flujo previo -- requirements.txt ahora es solo un alias de -e .[dev],
# no duplica versiones.
pip install -r requirements.txt
```

Los scripts siguen funcionando igual con `python final_runner.py`, etc.,
uses o no el modo editable.

4. Preparar datos
Coloca tu archivo quini6_historico.csv en data/raw/.
El archivo debe tener columnas: fecha, tradicional, la_segunda, revancha, siempre_sale.
💻 Código Fuente – Explicación por Módulo
📄 final_runner.py – Orquestador Central
Ejecuta el flujo completo:

Carga datos
Construye la combinación (optimizador agresivo, con fallback cuántico-híbrido)
Evalúa estabilidad avanzada y deriva conceptual
Determina validez del criterio (según la estabilidad)
Aplica política doctrinaria
Registra en memoria
Imprime informe
✅ No decide números → solo coordina módulos.

(src/predictive_analysis.py y src/probabilistic_filter.py existieron
antes como parte de este flujo, pero sus salidas nunca llegaban a
influir en la decisión final -- se calculaban y se descartaban. Se
sacaron del pipeline de final_runner.py para que el informe no sugiera
una influencia de "señal ML" que no existía. Siguen disponibles como
herramientas independientes vía run_check.py.)

📄 src/data_loader.py
Lee quini6_historico.csv
Valida formato
Devuelve DataFrame limpio
📄 Diagnóstico estadístico por modalidad
Función clave: diagnosticar_por_modalidad(df), dentro de final_runner.py.

Devuelve, por cada modalidad (Tradicional, La Segunda, Revancha, Siempre Sale):

Top 6 más y menos salidores.
📌 Uso doctrinario: contexto estructural, no base de decisión.

(Para el diagnóstico riguroso con test de chi-cuadrado e intervalos de
Wilson, ver src/statistical_diagnostics.py, en la sección "Refuerzo
técnico" más abajo.)

📄 src/predictive_analysis.py y src/probabilistic_filter.py
(herramientas independientes, no forman parte del pipeline de
decisión de final_runner.py -- ver nota más arriba)

src/predictive_analysis.py entrena modelos simples (ej. frecuencia,
recencia) y genera una "señal" a modo de ranking de números probables.
No predice el futuro. Se puede correr por separado con
python -m src.predictive_analysis, o ver run_check.py.

src/probabilistic_filter.py combina frecuencia histórica, recencia y
co-ocurrencia con suavizado bayesiano en un score. Se puede correr por
separado con python -m src.probabilistic_filter, o ver run_check.py.

📄 src/models/aggressive_tradicional_optimizer.py (y src/models/ensemble_model.py)
Integran múltiples fuentes en un único ranking:

Frecuencia histórica
Recencia (fríos emergentes)
Co-ocurrencia (números que salen juntos)
Resultado: ensemble_df / ensemble_numbers (números ordenados por prioridad)
📄 src/analysis/stability_monitor.py
Mide si el criterio es estable en el tiempo:

Persistence: ¿los mismos números aparecen repetidamente?
Window sensitivity: ¿el ranking cambia al variar el horizonte?
Entropy: ¿la distribución está concentrada o dispersa?
Robustness: ¿cuántos números son estables en el top-10?
📄 src/decision_validity.py
Clasifica el estado del criterio:

Estado
Condición
VALID
Alta persistencia + convergencia total entre ventanas
WEAK_VALID
Alta persistencia, pero divergencia en ventanas largas
INVALID
Baja persistencia o alta entropía
En tu ejecución actual: WEAK_VALID → exploración controlada.

📄 src/decision_doctrine.py – ¡NUEVO!
Define reglas de comportamiento:
DOCTRINE = {
    "WEAK_VALID": {
        "allowed_actions": ["EXPLORE"],
        "forbidden_actions": ["ACT"],
        "description": "Criterio razonable pero incompleto. Se permite exploración controlada."
    },
    # ... otros estados
}
✅ Separación de poderes:

decision_validity → evalúa
decision_doctrine → gobierna
exploration_policy → ejecuta
📄 src/exploration_policy.py
Aplica la política según doctrina:

Si WEAK_VALID → selecciona 6 números de un pool ampliado (top 12)
Si VALID → usa top 6 directamente
Si INVALID → ABSTAIN (no juega)
src/decision_memory.py
Registra cada decisión en data/memory/decision_memory.json
(el registro previo a este módulo, de la primera corrida de prototipo,
quedó archivado en data/memory/archive/):

json
{
  "timestamp": "2026-01-12T22:37:50",
  "criterion_state": "WEAK_VALID",
  "policy": "EXPLORE",
  "ensemble_numbers": [25, 39, 38, 14, 5, 29],
  "final_selection": [5, 14, 25, 29, 38, 39],
  "stability_metrics": { ... }
}
❌ Nunca guarda resultados reales → evita sesgo de confirmación.
📄 src/decision_report.py
Genera el informe técnico con:

Estado del criterio
Métricas de estabilidad
Números priorizados
Política aplicada
Advertencia sobre el azar
▶️ Ejecución
En PowerShell (con entorno activado):
python final_runner.py
Salida esperada:
🚀 INICIANDO SISTEMA DE DECISIÓN BAJO INCERTIDUMBRE
✅ Datos cargados (157 sorteos)
...
🧠 Validez del criterio: WEAK_VALID
🎲 Política aplicada: EXPLORE

============================================================
📄 INFORME DE DECISIÓN BAJO INCERTIDUMBRE
Fecha y hora: 2026-01-12 22:37:50

1️⃣ ESTADO DEL CRITERIO
Estado: WEAK_VALID
Motivo: Alta estabilidad interna sin convergencia completa entre ventanas

2️⃣ MÉTRICAS DE ESTABILIDAD
- persistence_mean: 0.8758
- window_sensitivity: [1.00, 0.75, 0.50]
- entropy: 3.5667
- robustness: 0.8461

3️⃣ RESULTADO DEL ENSAMBLE
Números priorizados: 25, 39, 38, 14, 5, 29

4️⃣ DIAGNÓSTICO HISTÓRICO POR MODALIDAD
🔹 Tradicional
  🔺 Más salidores: 14, 27, 25, 5, 34, 2
  🔻 Menos salidores: 30, 13, 33, 18, 32, 1
🔹 La Segunda
  🔺 Más salidores: 8, 44, 37, 26, 16, 33
  🔻 Menos salidores: 23, 10, 5, 4, 43, 31
...

5️⃣ POLÍTICA APLICADA
Acción: EXPLORE
Selección: 5, 14, 25, 29, 38, 39

7️⃣ ADVERTENCIA SOBRE EL AZAR
Este sistema no predice resultados futuros...
============================================================

✅ EJECUCIÓN COMPLETA
📊 Interpretación de Resultados
WEAK_VALID → el sistema detecta patrones locales, pero no globales.
EXPLORE → no fuerza una jugada, sino que explora dentro de un conjunto razonable.
Núcleo recurrente: 5, 14, 25, 29, 38, 39 aparecen consistentemente → no es casualidad, es estabilidad parcial.
Entropía ~3.56 → distribución equilibrada (no sesgada ni uniforme).
🔒 Normativa y Auditoría
Este sistema cumple con:

OE JEMGE 1060/10: Gestión de riesgos en sistemas automatizados.
ROP-11-06: Transparencia en procesos de decisión.
PON Cdo DE 3: Trazabilidad y no engaño.
Todo hallazgo debe interpretarse como indicio estadístico, no como certeza predictiva.

📞 Responsable Técnico
Sargento IV Gustavo Eduardo PAINEF
Departamento I Personal – Área de Auditoría de Seguridad Militar
Tercer Comando de Ejército – Argentina

✅ Listo para presentación ante Alto Mando
✅ Sin dependencia de internet ni servicios externos
✅ Código legible, modular y auditables
✅ Respetuoso del azar y la incertidumbre

📌 Nota final:
Este sistema ya no es un experimento. Es un marco doctrinario de decisión racional bajo incertidumbre estructural.
Su valor no está en "acertar", sino en actuar con disciplina cuando no se puede saber.

---

## 🆕 Refuerzo técnico (versión actual)

Esta versión agrega infraestructura de verificación y robustez, manteniendo
la doctrina original del proyecto (el sistema no predice, solo administra
información bajo incertidumbre).

### 📊 Backtesting walk-forward honesto

`src/backtesting.py` y `run_backtest.py` evalúan **todas** las estrategias
del proyecto (aleatoria, top-frecuencia, top-menos-frecuente, optimizador
agresivo, optimizador cuántico-híbrido y ensemble completo) contra los
sorteos históricos **reales**, con la misma vara y una regla estricta:
para evaluar el sorteo *i*, la estrategia solo puede usar información de
los sorteos *0..i-1* (nunca el sorteo que está tratando de "acertar", ni
sorteos futuros). Esto evita el sesgo de look-ahead que haría parecer útil
a cualquier estrategia sin serlo.

El resultado se compara contra la distribución **hipergeométrica exacta**
que tendría una selección de 6 números elegidos al azar (no una
simulación aproximada), y se aplica **corrección de Bonferroni** al
evaluar varias estrategias a la vez, para no confundir un falso positivo
por comparaciones múltiples con una ventaja real.

```powershell
python run_backtest.py --min-history 40
```

El reporte se guarda en `output/backtest_report.txt`.

#### 🔎 Hallazgo del backtest ampliado (dataset de ejemplo, 162 sorteos)

| Estrategia | Aciertos promedio | vs. azar (0.783 esperado) | ¿Significativa tras Bonferroni? |
|---|---|---|---|
| Aleatoria (control) | 0.689 | −0.094 | No |
| **Top-6 más frecuentes** | **1.090** | **+0.308** | **Sí (p=0.0018)** |
| Top-6 menos frecuentes | 0.459 | −0.324 | No |
| Optimizador agresivo | 0.697 | −0.086 | No |
| Optimizador cuántico-híbrido | 0.877 | +0.094 | No (p=0.020, no sobrevive Bonferroni) |
| Ensemble completo | 0.910 | +0.127 | No (p=0.516) |

Dos conclusiones honestas de esta tabla:

1. **Ni el optimizador "agresivo" ni el "cuántico-híbrido" ni el ensemble
   completo superan al azar de forma robusta.** Toda esa maquinaria
   adicional no rinde mejor -- y en el caso del optimizador agresivo,
   rinde peor -- que contar frecuencias a mano. El nombre de un módulo no
   es evidencia de que funcione: hay que medirlo, y ya está medido.
2. La única estrategia con ventaja estadísticamente robusta es la más
   simple de todas (top-6 frecuencia cruda), lo cual es sospechoso en sí
   mismo: si un truco tan simple "funcionara" contra un sorteo mecánico
   real, cualquiera podría explotarlo. Ver la nota sobre el dataset de
   ejemplo más abajo -- la explicación más probable no es que existe un
   patrón real, sino que el dataset de demostración no es
   estadísticamente uniforme.

> ⚠️ Nota sobre el dataset de ejemplo incluido: al correr el diagnóstico
> estadístico (`src/statistical_diagnostics.py`) sobre
> `data/raw/quini6_historico.csv`, el test de chi-cuadrado rechaza
> fuertemente la hipótesis de sorteo uniforme (p ≈ 0), y la desviación
> estándar observada de la frecuencia por número (7.54) es muy superior a
> la esperada bajo un sorteo genuinamente aleatorio con este tamaño de
> muestra (~4.55, según la varianza multinomial teórica). El número 14
> aparece 37 veces y el 30 solo 5 veces en 162 sorteos -- un rango así es
> estadísticamente improbable en un sorteo oficial auditado. Todo esto
> sugiere que el CSV de ejemplo es sintético/de demostración con un sesgo
> artificial incorporado, no un histórico real de la Lotería. **Antes de
> sacar cualquier conclusión, corré `run_backtest.py` con tu propio
> dataset de sorteos oficiales reales.**

### 📐 Diagnóstico estadístico riguroso

`src/statistical_diagnostics.py` reemplaza fórmulas de "confianza" ad-hoc
por herramientas estadísticas estándar:
- Test chi-cuadrado de bondad de ajuste (¿los datos son compatibles con
  un sorteo uniforme?).
- Intervalos de confianza de Wilson por número, para mostrar honestamente
  cuándo la diferencia entre números "calientes" y "fríos" está dentro
  del margen de error.

### 🧪 Suite de tests (pytest)

`tests/` cubre prácticamente todo `src/`: `data_loader`, `decision_validity`,
`decision_doctrine`, `decision_memory`, `decision_report`,
`exploration_policy`, `draw_checker`, `backtesting`,
`statistical_diagnostics`, `data_updater` (incluida la lógica de reintentos
de `_fetch_html` con red mockeada), los modelos (`frequency`, `recency`,
`cooccurrence`, `ensemble`, `statistical_entanglement`,
`aggressive_tradicional_optimizer`, `tradicional_optimizer`),
`predictive_analysis`, `probabilistic_filter`, `reporting/dashboard`,
`analysis/stability_monitor`, `analysis/drift_detector`, `run_check.py` y
`final_runner.py`.

```powershell
pip install -e .[dev]   # o: pip install -r requirements.txt (equivalente)
pytest tests/ -v
```

### 🛡️ Manejo de errores y logging

- `src/logging_config.py` centraliza logging a archivo
  (`output/quini6_lab.log`) y consola.
- `final_runner.py` ahora envuelve el pipeline central en un
  try/except que, ante cualquier error inesperado, aplica la política
  **FAILSAFE = ABSTAIN**: no se emite ninguna selección de números, en
  vez de crashear con un traceback crudo.
- `config/system_config.yaml` es la única fuente de verdad para los
  parámetros del sistema. Si falta o está corrupto, `final_runner.py`
  usa un `DEFAULT_CONFIG` mínimo de emergencia (no una configuración
  paralela completa) que solo evita el crash directo, y avisa en el
  modo impreso (`EMERGENCIA_SIN_CONFIG`) que está corriendo en ese
  modo degradado en vez de detenerse.
- Si falta el CSV de datos o tiene un formato inválido, se informa el
  problema de forma clara en vez de un stack trace.

### ✅ Corrección de doctrina (bug real encontrado y corregido)

Se detectó que `apply_exploration_policy()` podía devolver
`EXPLOIT_AGGRESSIVE` (la jugada más agresiva) incluso cuando
`decision_validity` marcaba el criterio como `INVALID`, porque la rama
basada en `confidence` ignoraba por completo el estado doctrinario. Esto
contradecía la doctrina explícita de `decision_doctrine.py`, que prohíbe
cualquier acción que no sea `ABSTAIN` en estado `INVALID`. Se corrigió
para que el estado `INVALID` fuerce `ABSTAIN` sin excepciones,
independientemente del valor de `confidence`. Ver test de regresión en
`tests/test_exploration_policy_and_draw_checker.py`.

**Segunda parte del mismo bug, encontrada después:** la corrección
anterior solo cubría `INVALID`. La rama de `confidence` seguía sin
distinguir `VALID` de `WEAK_VALID` -- devolvía `EXPLOIT_AGGRESSIVE`
(una acción de tipo `ACT`) con confianza alta en ambos casos, aunque
`decision_doctrine.py` prohíbe explícitamente `ACT` en estado
`WEAK_VALID` (solo permite `EXPLORE`). Esto no era solo teórico: las
fórmulas de `calculate_aggressive_confidence()` y
`calculate_tradicional_confidence_quantum()` tienen un piso matemático
de 0.5 (por una constante `+0.5` fija en la fórmula) y, verificado
empíricamente contra el dataset real en varios tamaños de historial,
siempre devuelven exactamente 1.0. Es decir: en cada corrida real del
sistema, `WEAK_VALID` terminaba en jugada completa, nunca en la
exploración cautelosa que la doctrina manda.

Se corrigió `apply_exploration_policy()` para que el *tipo* de acción
(`ACT` vs `EXPLORE` vs `ABSTAIN`) lo determine siempre
`decision_doctrine.py` según el estado, y `confidence` solo module la
variante agresiva dentro de ese tipo (o la baje a `ABSTAIN` si es muy
baja) -- nunca puede escalar más allá de lo que la doctrina permite
para el estado actual. Ver tests de regresión
`test_exploration_policy_weak_valid_never_escalates_to_act_even_with_high_confidence`
y `test_exploration_policy_valid_never_produces_explore_type_action`.

**Tercera parte, resuelta después: la fórmula de confianza en sí.**
`calculate_aggressive_confidence()` y
`calculate_tradicional_confidence_quantum()` se **eliminaron**.
Eran heurísticas ad-hoc de conteos ("2 calientes + 3 fríos ⇒ +0.5 fijo
de piso") nunca validadas por backtesting -- exactamente el tipo de
fórmula que `src/statistical_diagnostics.py` existe para reemplazar,
pero que nunca se conectó con `exploration_policy.py`.

En su lugar, `src/decision_validity.py` ahora expone
`calculate_stability_confidence(stability)`, que reutiliza las
**mismas** 4 métricas y umbrales que ya clasifican el criterio
(`MIN_PERSISTENCE`, `MIN_ROBUSTNESS`, `MIN_ENTROPY`,
`MIN_WINDOW_OVERLAP`): calcula la razón valor/umbral de cada una y
devuelve el mínimo (el eslabón más débil), recortado a `[0, 1]`. No es
una fórmula nueva sin medir -- es la misma vara con la que
`evaluate_decision_validity()` ya decide `VALID`/`WEAK_VALID`/`INVALID`,
solo que continua en vez de binaria.

Verificado empíricamente contra el dataset real en varios tamaños de
historial (15 a 92 sorteos): la confianza ahora **varía** con los
datos (0.677, 0.677, 0.677, 0.500, 0.677 según el subconjunto), en vez
de valer siempre 1.0 como las fórmulas que reemplaza. Y con un mismo
estado `WEAK_VALID`, un `window_overlap` decente da `EXPLORE_AGGRESSIVE`
mientras que uno muy bajo da `ABSTAIN` -- el gradiente de agresividad
que antes era matemáticamente inalcanzable ahora responde de verdad a
la fuerza real del criterio. Ver tests en
`tests/test_decision_validity_and_doctrine.py`.

### 🔄 Actualización automática del dataset (nuevo)

`update_data.py` busca sorteos publicados desde la última vez que se
actualizó el CSV y los agrega automáticamente, sin intervención manual.

```powershell
python update_data.py
```

También podés elegir actualizar (o no) al arrancar `final_runner.py`,
que ahora pregunta al inicio si querés buscar sorteos nuevos antes de
analizar.

**Cómo funciona y sus límites, explicados con honestidad:**

- El sitio **oficial** (Lotería de Santa Fe, quien organiza el sorteo)
  **bloquea el acceso automatizado** en su `robots.txt`. Por eso este
  módulo no scrapea el sitio oficial -- hacerlo violaría esa
  restricción explícita.
- En cambio, usa `tujugada.com.ar`, un agregador de terceros cuyo
  `robots.txt` sí permite acceso automatizado y publica los mismos
  resultados. El propio sitio aclara: *"En caso de discrepancia entre
  nuestros datos y el extracto oficial, tendrá validez este último"*.
  Este proyecto hereda esa misma limitación: es una fuente de
  conveniencia, no la fuente legal de verdad. **Ante cualquier duda
  sobre un resultado, verificá contra el extracto oficial en
  loteriasantafe.gov.ar.**
- Antes de cada request se vuelve a chequear `robots.txt` en tiempo
  real (no se asume permiso una vez y ya).
- Se usa un User-Agent identificable y hay una espera (`rate limit`)
  entre requests sucesivos, para no sobrecargar el sitio fuente.
- **Ningún sorteo se agrega sin pasar la misma validación de
  `src/data_loader.py`** (6 números únicos por modalidad, rango 0-45,
  fecha válida). Si el parseo falla o el sitio cambió su estructura,
  el sorteo se descarta y se informa el error -- nunca se escribe data
  dudosa en el CSV en silencio.
- Es **idempotente**: correrlo varias veces seguidas no duplica
  sorteos ya presentes.
- Si el sitio fuente no está disponible o cambió de diseño, el CSV
  existente **no se modifica** -- el sistema sigue funcionando
  normalmente con los datos que ya tenía.

Para correrlo de forma desatendida (por ejemplo, todos los domingos y
miércoles a la noche después del sorteo), se puede programar con el
**Programador de Tareas de Windows** apuntando a:
`...\venv\Scripts\python.exe update_data.py` con directorio de trabajo
en la carpeta del proyecto.

### 📝 Aclaración terminológica

Los módulos `aggressive_tradicional_optimizer.py`, `quantum_inspired.py`
y `statistical_entanglement.py` ahora incluyen advertencias explícitas en
su docstring: el vocabulario "agresivo"/"cuántico"/"entrelazamiento" es
metafórico. Todo el cálculo subyacente es estadística clásica
(frecuencia, recencia, co-ocurrencia) sobre datos históricos. Ninguna
técnica puede extraer ventaja predictiva de un sorteo mecánico
independiente sorteo a sorteo — usar `run_backtest.py` para verificarlo
con datos en vez de asumirlo por el nombre de la función.

## 📜 Licencia

Este proyecto está bajo licencia MIT. Ver [LICENSE](LICENSE) para el texto completo.

