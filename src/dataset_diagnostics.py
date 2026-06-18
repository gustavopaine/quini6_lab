"""
dataset_diagnostics.py

Diagnóstico empírico del dataset histórico.
NO genera decisiones.
NO optimiza jugadas.
Audita frecuencias, dispersión y extremos.

Función doctrinaria:
- Transparencia
- Control estadístico
- Legitimidad del proceso
"""

import pandas as pd
from collections import Counter

# Columnas esperadas en el DataFrame
DRAW_COLUMNS = ["n1", "n2", "n3", "n4", "n5", "n6"]

# Nombres de las columnas en el Excel original
MODALIDADES_EXCEL = {
    "tradicional": "tradicional",
    "la segunda": "la segunda",
    "revancha": "revancha",
    "siempre sale": "siempre sale",
}


def load_numbers(df: pd.DataFrame) -> list:
    """
    Extrae todos los números históricos en una lista plana.
    """
    return df[DRAW_COLUMNS].values.flatten().tolist()


def frequency_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Retorna tabla de frecuencias absolutas y relativas.
    """
    numbers = load_numbers(df)
    counter = Counter(numbers)

    freq_df = (
        pd.DataFrame(counter.items(), columns=["numero", "frecuencia"])
        .sort_values("frecuencia", ascending=False)
        .reset_index(drop=True)
    )

    freq_df["frecuencia_relativa"] = freq_df["frecuencia"] / freq_df["frecuencia"].sum()
    return freq_df


def top_and_bottom(freq_df: pd.DataFrame, n: int = 10) -> dict:
    """
    Obtiene los n números más y menos salidores.
    """
    return {
        "top": freq_df.head(n),
        "bottom": freq_df.tail(n).sort_values("frecuencia"),
    }


def global_stats(freq_df: pd.DataFrame) -> dict:
    """
    Métricas globales de dispersión.
    """
    return {
        "total_numbers": int(freq_df["frecuencia"].sum()),
        "unique_numbers": int(freq_df.shape[0]),
        "mean_frequency": float(freq_df["frecuencia"].mean()),
        "std_frequency": float(freq_df["frecuencia"].std()),
        "min_frequency": int(freq_df["frecuencia"].min()),
        "max_frequency": int(freq_df["frecuencia"].max()),
    }


def run_dataset_diagnostics(df: pd.DataFrame) -> dict:
    """
    Ejecuta diagnóstico completo del dataset (modalidad única, como 'tradicional').
    """
    freq_df = frequency_table(df)
    return {
        "stats": global_stats(freq_df),
        "top_bottom": top_and_bottom(freq_df),
        "frequency_table": freq_df,
    }


# --------------------------------------------------
# NUEVA FUNCIÓN: diagnóstico POR MODALIDAD
# --------------------------------------------------


def parse_combinacion(celda):
    """Convierte '02-18-22...' en [2,18,22,...]"""
    if pd.isna(celda) or celda == "":
        return []
    nums_str = str(celda).replace(" ", "").split("-")
    try:
        return [int(x) for x in nums_str]
    except:
        return []


def extraer_numeros_por_modalidad(df):
    """Extrae todos los números por modalidad desde el DataFrame crudo."""
    numeros_por_modalidad = {}
    for nombre_logico, col in MODALIDADES_EXCEL.items():
        if col in df.columns:
            numeros = []
            for valor in df[col].dropna():
                numeros.extend(parse_combinacion(valor))
            numeros_por_modalidad[nombre_logico] = numeros
    return numeros_por_modalidad


def calcular_frecuencias_por_modalidad(numeros_por_modalidad):
    """Calcula frecuencias para cada modalidad."""
    freq_por_modalidad = {}
    for modalidad, numeros in numeros_por_modalidad.items():
        if numeros:
            counter = Counter(numeros)
            freq_df = pd.DataFrame(counter.items(), columns=["numero", "frecuencia"])
            freq_df = freq_df.sort_values("frecuencia", ascending=False).reset_index(
                drop=True
            )
            freq_por_modalidad[modalidad] = freq_df
    return freq_por_modalidad


def top_bottom_por_modalidad(freq_por_modalidad, n=5):
    """Devuelve top y bottom por modalidad."""
    resultado = {}
    for modalidad, df in freq_por_modalidad.items():
        top = df.head(n)["numero"].tolist()
        bottom = df.tail(n).sort_values("frecuencia")["numero"].tolist()
        resultado[modalidad] = {"top": top, "bottom": bottom}
    return resultado


def run_dataset_diagnostics_by_modalidad(df):
    """
    Ejecuta diagnóstico completo por modalidad de sorteo.
    El DataFrame debe contener las columnas originales: 'tradicional', 'la segunda', etc.
    """
    numeros = extraer_numeros_por_modalidad(df)
    freqs = calcular_frecuencias_por_modalidad(numeros)
    return top_bottom_por_modalidad(freqs, n=5)


# --------------------------------------------------
# EJECUCIÓN DIRECTA (SOLO DIAGNÓSTICO)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data

    # Cargar datos SIN filtrar por modalidad (para diagnóstico por canal)
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad=None)
    diagnostics = run_dataset_diagnostics_by_modalidad(df)

    print("\n📊 DIAGNÓSTICO POR MODALIDAD DE SORTEO\n")

    for modalidad, stats in diagnostics.items():
        print(f"🔹 {modalidad.upper()}")
        print(f"  🔺 Más salidores: {', '.join(map(str, stats['top']))}")
        print(f"  🔻 Menos salidores: {', '.join(map(str, stats['bottom']))}\n")
