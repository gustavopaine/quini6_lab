"""
statistical_diagnostics.py

Diagnóstico estadístico RIGUROSO del dataset histórico.

Reemplaza las fórmulas de "confianza" ad-hoc (ej. `hot*0.3 + cold*0.2 + 0.5`)
por pruebas estadísticas estándar y verificables:

- Test chi-cuadrado de bondad de ajuste: ¿la frecuencia observada de cada
  número es compatible con un sorteo uniforme (equiprobable)?
- Intervalos de confianza (Wilson) para la proporción de aparición de
  cada número.
- Cálculo del tamaño de muestra necesario para detectar un sesgo dado
  con una potencia estadística razonable (para explicar por qué un
  dataset chico no permite conclusiones fuertes).

Ninguna función de este módulo produce una recomendación de juego.
Solo describe qué tan compatibles son los datos observados con la
hipótesis de un sorteo justo.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import chisquare, norm

TOTAL_NUMBERS = 46
NUMBER_COLUMNS = ["n1", "n2", "n3", "n4", "n5", "n6"]


def compute_frequency_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Frecuencia observada de cada número (0-45) en el historial.
    """
    counter = Counter({n: 0 for n in range(TOTAL_NUMBERS)})
    for col in NUMBER_COLUMNS:
        counter.update(df[col].tolist())

    freq_df = (
        pd.DataFrame({"numero": list(counter.keys()), "frecuencia": list(counter.values())})
        .sort_values("numero")
        .reset_index(drop=True)
    )
    return freq_df


def chi_square_uniformity_test(df: pd.DataFrame) -> dict:
    """
    Prueba si la distribución observada de números es compatible con un
    sorteo uniforme (todos los números igual de probables).

    H0: cada número tiene la misma probabilidad de salir.
    Un p-valor bajo (< 0.05) sugeriría que los datos NO son compatibles
    con un sorteo uniforme -- lo cual, para un juego auditado como
    Quini 6, sería inesperado y ameritaría revisar el dataset (errores
    de carga, muestra insuficiente) antes que asumir un "patrón" real.
    """
    freq_df = compute_frequency_table(df)
    observed = freq_df["frecuencia"].to_numpy()
    n_draws = len(df)
    expected_per_number = (n_draws * len(NUMBER_COLUMNS)) / TOTAL_NUMBERS
    expected = np.full(TOTAL_NUMBERS, expected_per_number)

    stat, p_value = chisquare(f_obs=observed, f_exp=expected)

    return {
        "n_draws": n_draws,
        "chi2_statistic": float(stat),
        "p_value": float(p_value),
        "expected_frequency_per_number": float(expected_per_number),
        "compatible_with_uniform_draw": bool(p_value >= 0.05),
        "interpretation": (
            "Los datos son estadísticamente compatibles con un sorteo "
            "uniforme (no hay evidencia de sesgo)."
            if p_value >= 0.05
            else "Los datos muestran una desviación estadísticamente "
            "significativa de la uniformidad. Con datasets chicos esto "
            "puede ocurrir por azar (falso positivo); no implica que un "
            "número sea 'más probable' en el futuro."
        ),
    }


def wilson_confidence_interval(successes: int, n: int, confidence: float = 0.95) -> tuple:
    """
    Intervalo de confianza de Wilson para una proporción. Más confiable
    que el intervalo normal simple cuando n es chico o la proporción es
    baja, que es exactamente el caso de un número individual en un
    dataset de ~150-200 sorteos.
    """
    if n == 0:
        return (0.0, 0.0)

    z = norm.ppf(1 - (1 - confidence) / 2)
    p_hat = successes / n
    denominator = 1 + z**2 / n
    center = (p_hat + z**2 / (2 * n)) / denominator
    margin = (z * np.sqrt((p_hat * (1 - p_hat) / n) + (z**2 / (4 * n**2)))) / denominator
    return (max(0.0, center - margin), min(1.0, center + margin))


def frequency_confidence_intervals(df: pd.DataFrame, confidence: float = 0.95) -> pd.DataFrame:
    """
    Para cada número, calcula la proporción observada de aparición por
    sorteo y su intervalo de confianza de Wilson. Útil para mostrar
    honestamente que las diferencias entre "números calientes" y
    "fríos" suelen estar dentro del margen de error.
    """
    freq_df = compute_frequency_table(df)
    n_draws = len(df)

    rows = []
    for _, row in freq_df.iterrows():
        num = int(row["numero"])
        freq = int(row["frecuencia"])
        lower, upper = wilson_confidence_interval(freq, n_draws, confidence)
        rows.append(
            {
                "numero": num,
                "apariciones": freq,
                "proporcion_observada": freq / n_draws if n_draws else 0.0,
                "ic_inferior": lower,
                "ic_superior": upper,
            }
        )

    result = (
        pd.DataFrame(rows)
        .sort_values("proporcion_observada", ascending=False)
        .reset_index(drop=True)
    )
    return result


def overlapping_intervals_warning(df: pd.DataFrame, top_n: int = 6) -> str:
    """
    Genera una advertencia legible si los intervalos de confianza de los
    números 'top' se solapan con los del resto -- lo cual, en un dataset
    de este tamaño, es lo esperable y confirma que no hay separación
    estadística real entre "calientes" y "fríos".
    """
    ci_df = frequency_confidence_intervals(df)
    top = ci_df.head(top_n)
    rest = ci_df.iloc[top_n:]

    if rest.empty:
        return "Dataset insuficiente para comparar top vs resto."

    top_min_lower = top["ic_inferior"].min()
    rest_max_upper = rest["ic_superior"].max()

    if top_min_lower <= rest_max_upper:
        return (
            f"Los intervalos de confianza de los {top_n} números más "
            f"frecuentes SE SOLAPAN con los del resto del universo de "
            f"números. Esto significa que, con los datos disponibles, "
            f"NO se puede afirmar con confianza estadística que esos "
            f"números tengan una probabilidad real distinta al resto."
        )
    return (
        f"Los intervalos de confianza de los {top_n} números más "
        f"frecuentes no se solapan con el resto (inusual). Aun así, "
        f"esto no implica causalidad ni persistencia futura: cada "
        f"sorteo es independiente."
    )


def build_diagnostics_report(df: pd.DataFrame) -> str:
    """Arma un reporte de texto combinando ambos diagnósticos."""
    chi2 = chi_square_uniformity_test(df)
    warning = overlapping_intervals_warning(df)

    lines = []
    lines.append("=" * 72)
    lines.append("📐 DIAGNÓSTICO ESTADÍSTICO RIGUROSO DEL DATASET")
    lines.append("=" * 72)
    lines.append(f"Sorteos analizados: {chi2['n_draws']}")
    lines.append(
        f"Frecuencia esperada por número (bajo uniformidad): {chi2['expected_frequency_per_number']:.2f}"
    )
    lines.append(f"Estadístico chi-cuadrado: {chi2['chi2_statistic']:.3f}")
    lines.append(f"p-valor: {chi2['p_value']:.4f}")
    lines.append(
        f"¿Compatible con sorteo uniforme?: {'Sí' if chi2['compatible_with_uniform_draw'] else 'No'}"
    )
    lines.append(f"Interpretación: {chi2['interpretation']}")
    lines.append("")
    lines.append(f"Intervalos de confianza (top vs resto): {warning}")
    lines.append("=" * 72)
    return "\n".join(lines)
