# Cómo probar quini6_lab en VS Code (Windows)

Este paquete es la versión **1.5.0** de quini6_lab (rama `mejoras-auditoria`), con los arreglos de la auditoría y estos agregados para probarlo:

| Agregado | Para qué sirve |
| --- | --- |
| `instalar.ps1` | Crea el entorno virtual, instala dependencias y corre los tests |
| `actualizar_datos.ps1` | Reemplaza el CSV de ejemplo por el histórico real descargado |
| `herramientas/construir_dataset.py` | Valida el histórico descargado y genera los CSV + informe de calidad |
| `.vscode/` | Intérprete, tests y botones de ejecución ya configurados |

Los cambios respecto de la v1.4.0 están en `CHANGELOG.md`.

## 1. Ubicar la carpeta

Descomprimí el ZIP en `Documentos`. Tiene que quedar `Documentos\quini6_lab\` con `README.md`, `final_runner.py` y estos scripts adentro.

## 2. Abrir en VS Code

*Archivo → Abrir carpeta…* → `Documentos\quini6_lab`. Si VS Code pregunta si confiás en la carpeta, respondé que sí. Si sugiere instalar las extensiones recomendadas (Python, Python Debugger, Ruff), aceptá.

## 3. Instalar (una sola vez)

En VS Code: *Terminal → Nueva terminal* y ejecutá:

```powershell
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Al final tenés que ver **254 passed** (todos los tests en verde).

Después: `Ctrl + Shift + P` → **Python: Select Interpreter** → `.\venv\Scripts\python.exe`.

## 4. Cargar el histórico real (recomendado)

El CSV que viene en `data/raw/` tiene los 26 sorteos de septiembre a noviembre de 2026, verificados contra el extracto oficial: alcanza para probar, no para analizar. Para cargar los 1.477 sorteos reales (2012–2026) que descargaste:

```powershell
powershell -ExecutionPolicy Bypass -File .\actualizar_datos.ps1
```

El script busca `quini6_crudo_q6r_2026-11-30.jsonl` en tu carpeta Descargas, lo valida, lo compara con el extracto oficial de los sorteos 3405–3430, guarda el CSV anterior como `data\raw\quini6_historico_ANTERIOR_ejemplo.csv` y deja el nuevo en `data\raw\quini6_historico.csv`.

Revisá el informe en `data\processed\calidad_dataset.md`. Archivos que genera en `data\processed\`:

- `quini6_historico.csv`: formato que lee la app (agrega la columna `concurso`).
- `quini6_sorteos_largo.csv`: una fila por sorteo y modalidad, con URL de origen.
- `quini6_historico_ultimos300.csv`: últimos 300 sorteos, para pruebas rápidas.
- `quini6_premios.csv`: ganadores e importes por categoría.
- `verificacion_oficial*.csv`: comparación contra el extracto oficial.
- `MANIFIESTO.json`: hashes SHA-256 para auditar.

## 5. Ejecutar

Panel **Ejecutar y depurar** (`Ctrl + Shift + D`) → elegí una configuración → ▶:

- **app principal**: valida los datos, genera la combinación candidata, mide estabilidad y backtest contra el azar, y decide. Hace preguntas en la terminal.
- **app principal sin preguntas + gráficos**: lo mismo sin preguntas; los gráficos quedan en `output\dashboards\`.
- **backtest (últimos 300 sorteos)**: compara las estrategias contra el azar en unos 25 segundos. Informe en `output\backtest_report.txt`.
- **backtest completo, 4 modalidades**: todo el historial, unos 10 minutos.

Tests: panel **Testing** (ícono del matraz) → ▶.

## Qué esperar

- Con los 26 sorteos del repo, la app se abstiene porque no hay datos suficientes para comparar contra el azar, y lo explica.
- Con el histórico completo, lo esperable es: uniformidad compatible con el azar, persistencia del ranking compatible con el azar, backtest sin ventaja y **abstención**. Ese es el resultado correcto para un sorteo justo; el informe muestra los p-valores que lo respaldan.

## Problemas frecuentes

| Mensaje | Solución |
| --- | --- |
| "la ejecución de scripts está deshabilitada" | Usá exactamente `powershell -ExecutionPolicy Bypass -File .\instalar.ps1` |
| "No se encontró Python 3.11 o superior" | Instalá Python desde python.org marcando *Add python.exe to PATH* y reabrí VS Code |
| `ModuleNotFoundError` al ejecutar | El intérprete elegido no es el de `venv` (paso 3) |
| `actualizar_datos.ps1` no encuentra el archivo | Copiá `quini6_crudo_q6r_2026-11-30.jsonl` a `data\raw\` o pasá la ruta con `-Crudo` |
