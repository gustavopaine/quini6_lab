📊 Sistema de Decisión Bajo Incertidumbre – QUINI 6
Versión Oficial 1.0 – Enero 2026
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
quini6_lab/
│
├── data/
│   └── raw/
│       └── quini6_historico.csv     ← Archivo de entrada (datos históricos)
│
├── src/
│   ├── data_loader.py               ← Carga y valida datos
│   ├── predictive_analysis.py       ← Genera señal ML (no decisoria)
│   ├── probabilistic_filter.py      ← Calcula pesos probabilísticos
│   ├── ensemble_decision.py         ← Combina señales
│   ├── stability_analysis.py        ← Mide persistencia y convergencia
│   ├── decision_validity.py         ← Clasifica estado: VALID / WEAK_VALID / INVALID
│   ├── exploration_policy.py        ← Aplica política según doctrina
│   ├── decision_doctrine.py         ← Define reglas de comportamiento (¡nuevo!)
│   ├── decision_report.py           ← Genera informe técnico
│   ├── decision_memory.py           ← Registra decisiones en JSON
│   └── dataset_diagnostics.py       ← Diagnóstico estadístico del dataset
│
├── final_runner.py                  ← Ejecutable principal
└── README.md                        ← Este documento

🔧 Requisitos
Windows 10/11
Python 3.10 o superior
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
Crea el archivo requirements.txt con este contenido:
pandas>=2.0.0
scikit-learn>=1.3.0
numpy>=1.24.0
Luego instala:
pip install -r requirements.txt
4. Preparar datos
Coloca tu archivo quini6_historico.csv en data/raw/.
El archivo debe tener columnas: fecha, tradicional, la_segunda, revancha, siempre_sale.
💻 Código Fuente – Explicación por Módulo
📄 final_runner.py – Orquestador Central
Ejecuta el flujo completo:

Carga datos
Genera señal ML
Filtra probabilísticamente
Construye ensamble
Evalúa estabilidad
Determina validez del criterio
Aplica política doctrinaria
Registra en memoria
Imprime informe
✅ No decide números → solo coordina módulos.

📄 src/data_loader.py
Lee quini6_historico.csv
Valida formato
Devuelve DataFrame limpio
📄 src/dataset_diagnostics.py – Diagnóstico Estadístico
Función clave: run_dataset_diagnostics(df)

Devuelve:

Frecuencia de cada número (0–45)
Top 10 más y menos salidores
Estadísticas globales (media, desvío, etc.)
Ejecución independiente:
python -m src.dataset_diagnostics
Salida ejemplo:
Top 10 más salidores: 14, 25, 27 (35 veces cada uno)
Top 10 menos salidores: 30 (5 veces), 13, 33, ...
📌 Uso doctrinario: contexto estructural, no base de decisión.
src/predictive_analysis.py
Entrena modelos simples (ej. frecuencia, recencia)
No predice el futuro → solo genera "señal" como insumo
Salida: ranking de números probables
📄 src/probabilistic_filter.py
Combina señales con suavizado bayesiano:

Frecuencia histórica
Recencia (última aparición)
Co-ocurrencia (números que salen juntos)
📄 src/ensemble_decision.py
Integra múltiples fuentes en un único ranking:

Señal ML
Filtro probabilístico
Resultado: ensemble_df (números ordenados por prioridad)
📄 src/stability_analysis.py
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
Registra cada decisión en data/decision_memory.json:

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
Su valor no está en “acertar”, sino en actuar con disciplina cuando no se puede saber.

