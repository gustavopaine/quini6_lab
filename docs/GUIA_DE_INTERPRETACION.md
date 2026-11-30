# Guía de interpretación del informe y de cómo jugar

Esta guía explica, sección por sección, qué muestra `python final_runner.py`, cómo leer cada número y qué conclusiones se pueden (y no se pueden) sacar. Los ejemplos son de la corrida del 30/11/2026 con el histórico real de 1.477 sorteos (concursos 1953 a 3430, junio de 2012 a noviembre de 2026).

**La conclusión, primero.** Con datos reales, todas las pruebas dicen lo mismo: el Quini 6 se comporta como un sorteo justo y ninguna estrategia basada en el historial acierta más que una elección al azar. Por eso el sistema se abstiene. Esto no es una falla del programa: es lo que tiene que pasar si el sorteo es limpio.

---

## 1. Calidad de datos

```
Filas: 1477 | Período: 2012-06-27 a 2026-11-29
Errores: 0 | Advertencias: 38
  tradicional: 1477 extracciones válidas  (igual en las 4 modalidades)
  [advertencia] línea 54 2012-12-27 -: fecha fuera de miércoles/domingo
```

| Qué mirar | Cómo leerlo |
| --- | --- |
| **Errores** | Deben ser 0. Un error (número repetido, fuera de 00-45, fecha inválida, concurso duplicado) invalida la fila y los análisis no la usan. |
| **Advertencias** | No invalidan nada; piden revisión. Las 38 de esta corrida son sorteos en días distintos de miércoles o domingo: casi todos caen en fechas de fiestas (Navidad, Año Nuevo, Semana Santa) o en feriados, cuando la Lotería mueve o agrega sorteos. Son reales. También se avisa cuando falta un concurso (el 2735, de diciembre de 2019, no está publicado en la fuente). |
| **Extracciones válidas** | Cantidad de sorteos usables por modalidad. Con 1.477 hay potencia para detectar sesgos importantes del bolillero, pero no diferencias pequeñas entre estrategias (ver sección 7). |

## 2. Diagnóstico histórico por modalidad

```
Tradicional: más=[31, 2, 6, 9, 38, 4] menos=[30, 35, 11, 34, 36, 23] | uniformidad p=0.762
```

- **"Más / menos salidores"** describen el pasado. **No** indican qué números saldrán: cada bolilla tiene la misma probabilidad en cada sorteo (6/46 = 13 %), haya salido mucho o poco antes.
- **Uniformidad p**: resultado de la prueba chi-cuadrado, que pregunta si las frecuencias observadas son compatibles con un sorteo en el que todos los números son igual de probables.
  - p ≥ 0,05: compatible con un sorteo justo. Las diferencias entre números son las que produce el azar.
  - p < 0,05: hay más desigualdad de la esperable. Primero hay que sospechar de los datos (errores de carga o datos no reales); recién después, de un sesgo físico.
- **En esta corrida:** p entre 0,547 y 0,857 en las cuatro modalidades. No hay ninguna señal de sesgo. Que el 31 haya salido más que el 30 es la variación normal del azar.

## 3. Combinación candidata

```
Combinación candidata: [31, 2, 16, 6, 9, 38]
```

La genera una heurística: los 2 números más frecuentes, los 3 más "atrasados" y 1 comodín por co-ocurrencia. **No es una recomendación de juego.** El sistema la somete a las pruebas siguientes y, si no las supera, no la emite. Tiene exactamente la misma probabilidad de ganar que cualquier otra combinación: 1 en 9.366.819.

## 4. Estabilidad

```
Persistencia del ranking (ventanas disjuntas): 0.233 | esperado al azar: 0.233 (p95 azar: 0.367)
p-valor contra el azar: 0.515 (100 simulaciones)
Solapamiento por ventana: 30 → 0.2, 50 → 0.2, 100 → 0.3
Robustez (peor ventana): 0.200
Entropía normalizada de frecuencias (1 = uniforme): 0.966
```

Pregunta: **¿los números "favoritos" del ensemble se repiten de un período a otro más de lo que se repetirían por casualidad?** Si un patrón fuera real, el top-10 de los últimos 30 sorteos debería parecerse al top-10 de los 30 anteriores.

| Métrica | Significado | Lectura de esta corrida |
| --- | --- | --- |
| Persistencia | Fracción promedio del top-10 que se repite entre ventanas consecutivas sin superposición | 0,233: se repiten 2 o 3 de 10 números |
| Esperado al azar | La misma métrica en 100 historiales simulados con sorteos perfectamente aleatorios | 0,233: **idéntico** a lo observado |
| p95 azar | El 95 % de los historiales aleatorios queda por debajo de este valor | Para ser señal, la persistencia debería superar 0,367 |
| p-valor | Probabilidad de ver una persistencia igual o mayor por puro azar | 0,515: la mitad de los historiales aleatorios ya lo logran. **No hay señal.** |
| Robustez | La peor ventana | 0,2 |
| Entropía | Qué tan pareja es la distribución de los últimos 30 sorteos (1 = perfectamente pareja) | 0,966: normal. Con 30 sorteos al azar, el 95 % de los casos da entre 0,954 y 0,981. |

**Regla práctica:** solo hay señal si el p-valor es menor que 0,05, y aun así hay que confirmarla con el backtest.

## 5. Cambio de distribución (deriva)

```
Cambio de distribución detectado: False
```

Compara la primera mitad del historial con la segunda, y los últimos 30 sorteos con los 100 anteriores, mediante una prueba de permutación. `False` significa que no hay evidencia de que el sorteo haya cambiado su comportamiento (por ejemplo, por un bolillero nuevo). Con sorteos justos, el detector da `True` alrededor del 5 % de las veces por azar; un `True` aislado no es concluyente.

## 6. Evidencia fuera de muestra (backtest)

```
Sorteos evaluados: 150 | aciertos promedio: 0.740 vs azar 0.783
p-valor: 0.7638 (alpha 0.0500) -> sin ventaja demostrada
```

Es la prueba más importante. Para cada uno de los últimos 150 sorteos, el sistema "vuelve en el tiempo" y genera la combinación usando **solo los sorteos anteriores**, sin mirar el resultado. Después cuenta cuántos números acertó.

- **0,783 aciertos por sorteo** es lo que logra cualquier combinación elegida al azar (cálculo exacto).
- **La heurística logró 0,740**: un poco menos que el azar.
- **p = 0,764**: si la heurística fuera tan buena como el azar, un resultado así o mejor aparecería el 76 % de las veces. No hay ninguna ventaja.

Para comparar todas las estrategias, corré `python run_backtest.py --ultimos 300`: el informe muestra cada una con su intervalo de confianza y el p-valor corregido por haber probado varias (Holm).

## 7. Estado del criterio y decisión

```
Estado: INVALID — El backtest fuera de muestra no muestra ventaja sobre el azar (p=0.764)
Acción: ABSTAIN
```

| Estado | Requisitos | Acción permitida |
| --- | --- | --- |
| VALID | Persistencia significativa (p < 0,05) **y** backtest significativo | Jugar la combinación (ACT) |
| WEAK_VALID | Persistencia significativa, sin backtest que la confirme | Solo explorar (EXPLORE) |
| INVALID | Cualquier otro caso | Abstenerse (ABSTAIN) |

**ABSTAIN no significa "no juegues nunca".** Significa: "el análisis no encontró ninguna razón estadística para preferir esta combinación sobre cualquier otra". La abstención es la respuesta honesta del sistema, no un error.

**Por qué es difícil que esto cambie:** una apuesta acierta en promedio 0,783 números, con un desvío de 0,778. Para detectar una estrategia que mejore apenas un 10 % hacen falta unos 600 sorteos evaluados; para un 5 %, unos 2.400. Con un sorteo mecánico auditado, la ventaja real esperada es cero.

## 8. Gráficos (`output/dashboards/`)

- **frequency_distribution**: frecuencia de cada número. Las barras van a ser desparejas; eso es normal y el chi-cuadrado dice que es compatible con el azar.
- **stability_timeline**: cómo cambia el ranking entre ventanas.
- **ensemble_composition**: qué aporta cada señal (frecuencia, recencia, co-ocurrencia) a la combinación candidata.
- **modalidad_comparison**: frecuencias por modalidad.

Todos describen el pasado. Ninguno anticipa el próximo sorteo.

---

## ¿Cómo conviene jugar, entonces?

Lo que sigue es información para decidir; cada uno decide si juega y cuánto.

### Lo que los datos permiten afirmar

1. **Todas las combinaciones tienen la misma probabilidad.** 01-02-03-04-05-06 tiene la misma chance que 31-02-16-06-09-38: 1 en 9.366.819 por modalidad.
2. **El historial no ayuda a acertar.** Números "calientes", "fríos", "atrasados", pares que "salen juntos": ninguno supera al azar en el backtest con 14 años de datos.
3. **Lo que sí podés controlar es con cuántos repartirías el premio.** Mucha gente elige fechas (números hasta el 31), secuencias, patrones del cartón o los "más salidores" que publican los diarios. Si ganás con una combinación popular, el pozo se divide entre más ganadores. Elegir combinaciones menos populares (por ejemplo, incluyendo números del 32 al 45 y evitando secuencias y patrones) **no aumenta la probabilidad de ganar**, pero puede aumentar lo que cobrarías si ganás. Es la única ventaja con fundamento, y se aplica al premio, no al acierto.
4. **Elegir al azar es tan bueno como cualquier método** y evita sin esfuerzo las combinaciones populares.

### Probabilidades de una apuesta simple (exactas)

| Aciertos en una modalidad | Probabilidad | Una vez cada |
| --- | --- | --- |
| 6 | 0,000011 % | 9.366.819 apuestas |
| 5 | 0,0026 % | 39.028 |
| 4 | 0,125 % | 801 |
| 3 | 2,1 % | 47 |

- **Tradicional y La Segunda** pagan con 4, 5 o 6 aciertos. Sacar al menos 4 en una de las dos ocurre aproximadamente 1 vez cada 392 boletas.
- **Revancha** paga solo con 6.
- **Siempre Sale** siempre tiene ganadores (6, si no 5, y así), pero en la práctica suele pagarse con 5 aciertos: 1 en 39.028 por boleta.
- **Premio Extra**: con 16 a 18 números únicos entre Tradicional, La Segunda y Revancha, acertar 6 de esa unión ocurre entre 1 vez cada 505 y 1 vez cada 1.170 boletas. El premio es chico y se reparte entre cientos de ganadores.

### Valor esperado

En un juego poceado, solo una parte de la recaudación vuelve como premios (según el reglamento de 2005, por ejemplo, 40 % para Tradicional). En promedio, cada peso apostado devuelve bastante menos de un peso. Puede valer como entretenimiento; no funciona como inversión ni como forma de recuperar pérdidas.

### Recomendaciones prácticas

- Definí de antemano un monto mensual que puedas perder sin problema y no lo superes.
- No aumentes la apuesta para "recuperar" lo perdido: los sorteos no tienen memoria.
- Si vas a elegir números, usá la herramienta solo para evitar combinaciones populares, no para buscar "las que van a salir".
- Si el juego deja de ser un entretenimiento, consultá a un profesional o a los programas de juego responsable de tu provincia.

### Lo que este sistema nunca va a poder hacer

Predecir el próximo sorteo. Si alguna vez el informe mostrara VALID con datos reales, lo primero es revisar los datos y repetir la prueba con sorteos nuevos (fuera de muestra) antes de creerle.
