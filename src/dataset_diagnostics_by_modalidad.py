"""
dataset_diagnostics_by_modalidad.py

Diagnóstico empírico del dataset histórico por modalidad:
- Tradicional
- La Segunda
- Revancha
- Siempre Sale

NO decide.
NO optimiza.
Solo describe frecuencias por canal.

Función doctrinaria:
- Transparencia estructural
- Control estadístico por universo
- Legitimidad del proceso
"""

import pandas as pd
from collections import Counter
import os

# Modalidades esperadas en el CSV
MODALIDADES = ["tradicional", "la segunda", "revancha", "siempre sale"]


def parse_combinacion(celda):
    """Convierte '02-18-22...' en [2,18,22,...]"""
    if pd.isna(celda) or celda == "":
        return []
    nums_str = str(celda).replace(" ", "").split("-")
    try:
        return [int(x) for x in nums_str]
    except ValueError:
        return []


def cargar_dataset_crudo(filepath: str) -> pd.DataFrame:
    """Carga el CSV sin filtrar por modalidad."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]
    # Filtrar filas con fecha válida
    df = df[df["fecha"].notna()]
    df = df[df["fecha"].str.match(r"\d{4}-\d{2}-\d{2}", na=False)]
    return df.reset_index(drop=True)


def diagnosticar_modalidad(series: pd.Series, n_top=5):
    """Analiza una serie de combinaciones (ej. df['tradicional'])"""
    todos_numeros = []
    for valor in series.dropna():
        todos_numeros.extend(parse_combinacion(valor))

    if not todos_numeros:
        return {"top": [], "bottom": []}

    counter = Counter(todos_numeros)
    freq_df = pd.DataFrame(counter.items(), columns=["numero", "frecuencia"])
    freq_df = freq_df.sort_values("frecuencia", ascending=False).reset_index(drop=True)

    top = freq_df.head(n_top)["numero"].tolist()
    bottom = freq_df.tail(n_top).sort_values("frecuencia")["numero"].tolist()

    return {"top": top, "bottom": bottom}


def run_diagnostics_by_modalidad(filepath: str = "data/raw/quini6_historico.csv"):
    """Ejecuta diagnóstico para las 4 modalidades."""
    df = cargar_dataset_crudo(filepath)
    resultado = {}

    for modalidad in MODALIDADES:
        if modalidad in df.columns:
            resultado[modalidad] = diagnosticar_modalidad(df[modalidad])
        else:
            resultado[modalidad] = {"top": [], "bottom": []}

    return resultado


# --------------------------------------------------
# EJECUCIÓN DIRECTA
# --------------------------------------------------

if __name__ == "__main__":
    diag = run_diagnostics_by_modalidad()

    print("\n📊 DIAGNÓSTICO POR MODALIDAD DE SORTEO\n")

    for modalidad, stats in diag.items():
        print(f"🔹 {modalidad.title()}")
        print(f"  🔺 Más salidores: {', '.join(map(str, stats['top']))}")
        print(f"  🔻 Menos salidores: {', '.join(map(str, stats['bottom']))}\n")
