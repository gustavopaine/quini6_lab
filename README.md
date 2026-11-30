# quini6_lab

Laboratorio de análisis estadístico del **Quini 6** (Lotería de Santa Fe, Argentina): valida el histórico de sorteos, calcula probabilidades exactas, compara estrategias de selección contra el azar con backtesting sin fuga de información y emite una decisión trazable (jugar, explorar o abstenerse) solo cuando hay evidencia estadística.

> **El sistema no predice sorteos.** El Quini 6 es un sorteo mecánico auditado: cada número tiene la misma probabilidad en cada extracción, independientemente del pasado. Con datos reales, lo esperable (y lo que el sistema informa) es que ninguna estrategia supera al azar y la decisión correcta es abstenerse.

Versión 1.5.0 · Autor: Gustavo Eduardo Painef · Licencia MIT

## Instalación (Windows, VS Code)

Ver la guía paso a paso en [`PRUEBA_EN_VSCODE.md`](PRUEBA_EN_VSCODE.md). Resumen:

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1        # entorno, dependencias y tests
powershell -ExecutionPolicy Bypass -File .\actualizar_datos.ps1 # carga el histórico real descargado
```

En otros sistemas: `python -m venv venv`, activar el entorno, `pip install -e .[dev]` y `pytest`. Requiere Python 3.11 o superior.

## Uso

| Comando | Qué hace |
| --- | --- |
| `python final_runner.py` | Pipeline completo con preguntas interactivas |
| `python final_runner.py --no-interactivo [--dashboard]` | Igual, sin preguntas (tareas programadas, CI) |
| `python run_backtest.py --ultimos 300` | Backtest de todas las estrategias sobre los últimos 300 sorteos |
| `python run_backtest.py --modalidad todas` | Backtest por cada modalidad |
| `python update_data.py` | Agrega sorteos nuevos desde tujugada.com.ar (respeta robots.txt) |
| `python herramientas/construir_dataset.py CRUDO SALIDA [OFICIAL]` | Construye el dataset validado desde una descarga cruda |

## Cómo interpretar el informe

Guía completa, sección por sección, en [`docs/GUIA_DE_INTERPRETACION.md`](docs/GUIA_DE_INTERPRETACION.md). Resumen de la corrida con el histórico real (1.477 sorteos, 2012–2026):

| Sección del informe | Valor | Lectura |
| --- | --- | --- |
| Calidad de datos | 0 errores, 38 advertencias | Datos válidos. Las advertencias son sorteos de fiestas o feriados, fuera de miércoles/domingo. |
| Uniformidad (chi-cuadrado) | p = 0,55 a 0,86 | Las 4 modalidades son compatibles con un sorteo justo. |
| "Más / menos salidores" | p. ej. 31, 2, 6 | Describe el pasado; no cambia la probabilidad futura (6/46 por número). |
| Persistencia del ranking | 0,233 vs 0,233 al azar (p = 0,51) | Idéntica al azar: no hay patrón. |
| Cambio de distribución | False | El sorteo no cambió su comportamiento. |
| Backtest de la estrategia | 0,740 aciertos vs 0,783 al azar (p = 0,76) | Sin ventaja; incluso apenas por debajo del azar. |
| Decisión | INVALID → ABSTAIN | No hay razón estadística para preferir una combinación sobre otra. |

**Regla general:** un resultado solo es señal si su p-valor es menor que 0,05 **y** se confirma en el backtest fuera de muestra. Un p-valor alto significa "compatible con el azar".

## ¿Cómo conviene jugar?

- **Todas las combinaciones tienen la misma probabilidad:** 1 en 9.366.819 de acertar 6 en cada modalidad. Ningún método basado en el historial la mejora.
- **Lo único controlable es con cuántos repartirías el premio.** Las combinaciones populares (fechas hasta el 31, secuencias, patrones del cartón, "los más salidores") se comparten más si salen. Evitarlas no aumenta la chance de ganar, pero puede aumentar lo cobrado si ganás.
- **Elegir al azar es tan bueno como cualquier sistema** y evita las combinaciones populares sin esfuerzo.
- **El valor esperado es negativo:** jugá un monto fijo que puedas perder, como entretenimiento, y nunca para recuperar pérdidas.

Probabilidades exactas por modalidad y detalle en la [guía](docs/GUIA_DE_INTERPRETACION.md#cómo-conviene-jugar-entonces).

## Datos

- `data/raw/quini6_historico.csv`: histórico en uso. Columnas `fecha, tradicional, la_segunda, revancha, siempre_sale, concurso`; cada modalidad como `NN-NN-NN-NN-NN-NN`.
- El repositorio incluye los concursos 3405–3430 (sep–nov 2026), **verificados uno por uno contra el extracto oficial** de la Lotería de Santa Fe.
- El histórico completo 2012–2026 (concursos 1953–3430) se obtiene de quini-6-resultados.com.ar y se carga con `actualizar_datos.ps1`, que valida cada fila, lo compara con el extracto oficial y genera `data/processed/calidad_dataset.md` con hashes SHA-256.
- `data/archive/` conserva el CSV de la v1.4, que **contenía sorteos sintéticos**; no debe usarse.

Toda la validación (rango 00–45, 6 números distintos, fechas, duplicados, concursos faltantes, días de sorteo) está en `src/data_loader.py::validate_dataset` y no corrige nada en silencio.

## Arquitectura

```
src/
  rules/            Motor reglamentario: universo, modalidades, premios, Siempre Sale,
                    Premio Extra, probabilidades exactas. Única fuente de verdad.
  data_loader.py    Carga y validación completa con reporte de calidad
  data_updater.py   Actualización desde la web (conflictos informados, nunca pisados)
  models/           Heurísticas de ranking (frecuencia, recencia, co-ocurrencia, ensemble,
                    optimizadores). Deterministas y vectorizadas. Sin ventaja demostrada.
  analysis/         Estabilidad (contra el azar, por simulación) y cambio de distribución
                    (prueba de permutación)
  backtesting.py    Walk-forward sin fuga, prueba exacta de la media, Bonferroni y Holm
  statistical_diagnostics.py  Chi-cuadrado de uniformidad e intervalos de Wilson
  decision_*.py, exploration_policy.py  Decisión basada en evidencia y su registro
  reporting/        Gráficos
herramientas/       Construcción del dataset a partir de la descarga cruda
```

## Metodología

| Pregunta | Método | Por qué |
| --- | --- | --- |
| ¿Probabilidad de k aciertos? | Hipergeométrica exacta (C(46,6) = 9.366.819) | Cálculo exacto, verificado por enumeración y Monte Carlo en los tests |
| ¿Los números salen de forma uniforme? | Chi-cuadrado + IC de Wilson por número | Detecta errores de carga o datos no reales |
| ¿Una estrategia supera al azar? | Backtest walk-forward (solo usa sorteos anteriores) + prueba exacta de la suma de aciertos + Holm | Sin fuga de información y con control de falsos positivos por probar muchas estrategias |
| ¿El ranking es "estable"? | Solapamiento entre ventanas disjuntas vs. historiales simulados al azar (p-valor) | Una estabilidad que también aparece al azar no es señal |
| ¿Cambió la distribución? | Prueba de permutación del chi-cuadrado de homogeneidad | Falsos positivos controlados en alpha |

**Regla de decisión:** `VALID` (permite jugar) exige persistencia significativa **y** backtest fuera de muestra significativo; `WEAK_VALID` (solo explorar) exige persistencia significativa; en cualquier otro caso `INVALID` → abstención. El informe muestra siempre los p-valores y la referencia del azar.

**Potencia estadística:** una apuesta de 6 números acierta en promedio 0,783 números (desvío 0,778). Detectar una mejora real del 10 % requiere unos 600 sorteos evaluados; del 5 %, unos 2.400.

## Reglamento implementado

Base: Reglamento de QUINI-6, Lotería de Santa Fe, actualizado al 24/08/2005. Confirmadas: universo 00–45; Tradicional y La Segunda (6/5/4 aciertos); Revancha (6); Siempre Sale (premia la mayor cantidad de aciertos con ganadores); Premio Extra sobre los números únicos de Tradicional, La Segunda y Revancha. **Pendientes de validar con el reglamento vigente** (marcadas en `src/rules/ruleset.py`): segundo premio del Premio Extra, exclusión de ganadores con 6 aciertos, acumulación de vacantes, jugadas extraordinarias, precios y porcentajes de pozo.

## Calidad

- 250+ tests (`pytest`): reglas, probabilidades, validación de datos, calibración de las pruebas estadísticas bajo el azar, ausencia de fuga de información, reproducibilidad y pipeline completo.
- CI en GitHub Actions: Ubuntu y Windows, Python 3.11–3.13, más `ruff`.
- Todo resultado aleatorio usa semilla configurable (`config/system_config.yaml`).

## Limitaciones conocidas

- El histórico disponible empieza en el concurso 1953 (junio de 2012); falta el 2735 (diciembre de 2019).
- Los importes de premios del agregador pueden diferir levemente del extracto oficial; el extracto oficial prevalece.
- Las heurísticas de `src/models/` se conservan como estrategias de laboratorio: su nombre ("agresivo", "cuántico") es histórico y no implica ventaja.

## Juego responsable

En un juego poceado el valor esperado de una apuesta es negativo. Si el juego deja de ser entretenimiento, buscá ayuda profesional.
