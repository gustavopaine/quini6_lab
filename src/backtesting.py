"""
backtesting.py

Motor de backtesting walk-forward para evaluar estrategias del sistema
contra sorteos históricos REALES.

PRINCIPIO METODOLÓGICO (crítico para que el backtest sea honesto):
    Para el sorteo i, una estrategia solo puede usar información de los
    sorteos 0..i-1. Nunca puede "ver" el sorteo que está tratando de
    acertar, ni sorteos futuros. Esto se llama "walk-forward" y evita
    el sesgo de look-ahead que haría parecer útil a cualquier estrategia.

QUÉ MIDE ESTE MÓDULO:
    Cuántos números acierta cada estrategia, sorteo a sorteo, y compara
    ese resultado contra la distribución teórica que tendría una
    selección de 6 números elegida completamente al azar (distribución
    hipergeométrica exacta, no simulada). Si una estrategia no supera
    de forma estadísticamente significativa a la selección aleatoria,
    no hay evidencia de que tenga valor predictivo.

ADVERTENCIA DOCTRINARIA:
    Quini 6 es un sorteo mecánico de bolillas. Cada sorteo es un evento
    independiente: la probabilidad de cualquier número en el próximo
    sorteo NO depende de la frecuencia, recencia o co-ocurrencia
    histórica. Este módulo existe para VERIFICAR esa premisa con datos,
    no para encontrar una forma de rodearla.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
import pandas as pd
from scipy.stats import binomtest, hypergeom

from src.rules import NUMBERS_PER_DRAW, UNIVERSE_SIZE, hit_probability

TOTAL_NUMBERS = UNIVERSE_SIZE  # números posibles: 00-45 (fuente: src.rules)
NUMBER_COLUMNS = [f"n{i}" for i in range(1, NUMBERS_PER_DRAW + 1)]

Strategy = Callable[[pd.DataFrame], list]


# ============================================================
# DISTRIBUCIÓN TEÓRICA DE ACIERTOS AL AZAR (hipergeométrica)
# ============================================================
#
# Elegir 6 números al azar de un universo de 46 y compararlos contra
# los 6 números realmente sorteados es exactamente el modelo
# hipergeométrico: N=46 (población), K=6 (éxitos en la población),
# n=6 (tamaño de la muestra elegida).


def theoretical_hit_distribution() -> pd.DataFrame:
    """
    Devuelve la distribución de probabilidad EXACTA del número de
    aciertos (0 a 6) para una selección de 6 números elegidos al azar
    sin reposición de un universo de 46.
    """
    rv = hypergeom(TOTAL_NUMBERS, NUMBERS_PER_DRAW, NUMBERS_PER_DRAW)
    hits = np.arange(0, NUMBERS_PER_DRAW + 1)
    probs = rv.pmf(hits)
    return pd.DataFrame({"aciertos": hits, "probabilidad": probs})


def theoretical_mean_hits() -> float:
    """Valor esperado de aciertos para una selección puramente aleatoria."""
    dist = theoretical_hit_distribution()
    return float((dist["aciertos"] * dist["probabilidad"]).sum())


def exact_total_hits_pvalue(total_hits: int, n_draws: int) -> float:
    """P(suma de aciertos >= total_hits) en n sorteos si la estrategia elige al azar.

    Distribución exacta: convolución n-ésima de la hipergeométrica de un sorteo
    (los sorteos son independientes). Reemplaza al test binomial sobre ">= 3
    aciertos", que con pocos cientos de sorteos casi nunca podía detectar nada.
    """
    pmf_one = np.array([hit_probability(k) for k in range(NUMBERS_PER_DRAW + 1)])
    dist = np.array([1.0])
    for _ in range(n_draws):
        dist = np.convolve(dist, pmf_one)
    if total_hits <= 0:
        return 1.0
    return float(min(1.0, max(0.0, dist[total_hits:].sum())))


def holm_adjust(p_values: list) -> list:
    """Corrección de Holm-Bonferroni (controla el error de familia, menos conservadora que Bonferroni)."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


# ============================================================
# ESTRATEGIAS DE REFERENCIA (BASELINES)
# ============================================================


def strategy_random(df_history: pd.DataFrame, rng: Optional[np.random.Generator] = None) -> list:
    """Selección puramente aleatoria. Sirve como control/baseline."""
    rng = rng or np.random.default_rng()
    return sorted(rng.choice(TOTAL_NUMBERS, size=NUMBERS_PER_DRAW, replace=False).tolist())


def strategy_top_frequency(df_history: pd.DataFrame) -> list:
    """Los 6 números más frecuentes en el historial disponible hasta el momento."""
    from collections import Counter

    counter = Counter()
    for col in NUMBER_COLUMNS:
        counter.update(df_history[col].tolist())
    return [num for num, _ in counter.most_common(NUMBERS_PER_DRAW)]


def strategy_least_frequent(df_history: pd.DataFrame) -> list:
    """Los 6 números menos frecuentes ('más fríos'). Baseline opuesto."""
    from collections import Counter

    counter = Counter({n: 0 for n in range(TOTAL_NUMBERS)})
    for col in NUMBER_COLUMNS:
        counter.update(df_history[col].tolist())
    ordered = sorted(counter.items(), key=lambda kv: (kv[1], kv[0]))
    return [num for num, _ in ordered[:NUMBERS_PER_DRAW]]


# ------------------------------------------------------------------
# Estrategias "reales" del proyecto, adaptadas a la interfaz del
# backtest (reciben solo el historial disponible hasta el momento).
# Se incluyen para medirlas con la MISMA vara que los baselines, en
# vez de asumir que su nombre ("agresivo", "cuántico") implica ventaja.
# ------------------------------------------------------------------


def strategy_aggressive_optimizer(df_history: pd.DataFrame) -> list:
    """Wrapper de src.models.aggressive_tradicional_optimizer para el backtest."""
    from src.models.aggressive_tradicional_optimizer import optimize_tradicional_aggressive

    return optimize_tradicional_aggressive(df_history, n=NUMBERS_PER_DRAW)


def strategy_quantum_hybrid(df_history: pd.DataFrame) -> list:
    """Wrapper de src.models.tradicional_optimizer (cuántico-híbrido) para el backtest."""
    from src.models.tradicional_optimizer import optimize_tradicional_hybrid

    return optimize_tradicional_hybrid(df_history, n=NUMBERS_PER_DRAW)


def strategy_ensemble(df_history: pd.DataFrame) -> list:
    """Wrapper de src.models.ensemble_model (frecuencia+recencia+co-ocurrencia)."""
    from src.models.ensemble_model import get_ensemble_recommendation

    return get_ensemble_recommendation(df_history, n=NUMBERS_PER_DRAW)


def default_strategies() -> dict:
    """
    Registro central de estrategias evaluables. Cambiar acá para que
    tanto run_backtest.py como cualquier otro consumidor usen siempre
    el mismo conjunto de estrategias.
    """
    return {
        "aleatoria (control)": strategy_random,
        "top-6 más frecuentes": strategy_top_frequency,
        "top-6 menos frecuentes": strategy_least_frequent,
        "optimizador agresivo": strategy_aggressive_optimizer,
        "optimizador cuántico-híbrido": strategy_quantum_hybrid,
        "ensemble (frecuencia+recencia+co-ocurrencia)": strategy_ensemble,
    }


# ============================================================
# NÚCLEO DEL BACKTEST (WALK-FORWARD)
# ============================================================


@dataclass
class BacktestResult:
    strategy_name: str
    n_draws_evaluated: int
    hits_per_draw: list = field(default_factory=list)
    errors: list = field(
        default_factory=list
    )  # (índice del sorteo, mensaje) de fallos de la estrategia

    @property
    def mean_hits(self) -> float:
        return float(np.mean(self.hits_per_draw)) if self.hits_per_draw else float("nan")

    @property
    def hit_distribution(self) -> pd.DataFrame:
        counts = pd.Series(self.hits_per_draw).value_counts().sort_index()
        full_index = pd.Index(range(0, NUMBERS_PER_DRAW + 1), name="aciertos")
        counts = counts.reindex(full_index, fill_value=0)
        return counts.rename("frecuencia").reset_index()

    def compare_to_chance(self) -> dict:
        """
        Compara el desempeño observado contra el azar teórico usando:
        - Diferencia de medias (aciertos observados vs esperados)
        - Test binomial sobre la proporción de sorteos con >=3 aciertos
          (evento poco frecuente al azar, umbral razonable para detectar
          una señal real si existiera)
        """
        if not self.hits_per_draw:
            return {"error": "Sin datos suficientes para comparar"}

        expected_mean = theoretical_mean_hits()
        observed_mean = self.mean_hits

        dist = theoretical_hit_distribution()
        p_at_least_3 = float(dist.loc[dist["aciertos"] >= 3, "probabilidad"].sum())

        successes = sum(1 for h in self.hits_per_draw if h >= 3)
        n = len(self.hits_per_draw)

        test = binomtest(successes, n, p_at_least_3, alternative="greater")
        total_hits = int(sum(self.hits_per_draw))
        p_mean = exact_total_hits_pvalue(total_hits, n)
        sd_mean = float(
            np.sqrt(((dist["aciertos"] - expected_mean) ** 2 * dist["probabilidad"]).sum() / n)
        )

        return {
            # Prueba principal: media de aciertos contra su distribución exacta bajo azar.
            "p_value_mean_hits": p_mean,
            "mean_hits_ci95": (observed_mean - 1.96 * sd_mean, observed_mean + 1.96 * sd_mean),
            "p_value_rate_3plus": test.pvalue,
            "n_draws": n,
            "observed_mean_hits": observed_mean,
            "expected_mean_hits_random": expected_mean,
            "delta_vs_random": observed_mean - expected_mean,
            "observed_rate_3plus": successes / n,
            "expected_rate_3plus_random": p_at_least_3,
            "p_value_beats_random": p_mean,
            "statistically_significant_edge_at_0.05": p_mean < 0.05,
        }


def _extract_draw_numbers(row: pd.Series) -> set:
    return set(int(row[c]) for c in NUMBER_COLUMNS)


def run_backtest(
    df: pd.DataFrame,
    strategy: Strategy,
    strategy_name: str,
    min_history: int = 30,
    seed: Optional[int] = 42,
) -> BacktestResult:
    """
    Ejecuta un backtest walk-forward de una estrategia sobre el DataFrame
    histórico completo.

    Args:
        df: DataFrame con columnas ['fecha','n1'..'n6'], ordenado
            cronológicamente ascendente (como lo devuelve data_loader).
        strategy: función que recibe el historial DISPONIBLE HASTA ESE
            MOMENTO (sin incluir el sorteo a evaluar) y devuelve una
            lista de 6 números.
        strategy_name: nombre identificador para el reporte.
        min_history: cantidad mínima de sorteos previos requeridos antes
            de empezar a evaluar (evita estrategias con datos insuficientes).
        seed: semilla para estrategias que usan aleatoriedad (ej. random).

    Returns:
        BacktestResult con los aciertos sorteo a sorteo.
    """
    if len(df) <= min_history:
        raise ValueError(
            f"Historial insuficiente: hay {len(df)} sorteos, se requieren "
            f"al menos {min_history + 1} para backtestear con min_history={min_history}."
        )

    rng = np.random.default_rng(seed)
    hits_per_draw = []
    errors = []
    accepts_rng = strategy is strategy_random or getattr(strategy, "accepts_rng", False)

    for i in range(min_history, len(df)):
        history = df.iloc[:i]  # SOLO pasado, nunca el sorteo i ni futuros
        actual_draw = _extract_draw_numbers(df.iloc[i])
        try:
            prediction = strategy(history, rng=rng) if accepts_rng else strategy(history)
            if len(set(prediction)) != NUMBERS_PER_DRAW:
                raise ValueError(
                    f"la estrategia devolvió {prediction} (se esperan 6 números distintos)"
                )
        except Exception as e:  # noqa: BLE001 - se registra y se informa, no se oculta
            # Se cuenta como 0 aciertos para no abortar, pero queda registrado y
            # el reporte lo muestra: un backtest con errores no es concluyente.
            errors.append((i, str(e)))
            prediction = []
        hits_per_draw.append(len(set(prediction) & actual_draw))

    return BacktestResult(
        strategy_name=strategy_name,
        n_draws_evaluated=len(hits_per_draw),
        hits_per_draw=hits_per_draw,
        errors=errors,
    )


def run_full_comparison(
    df: pd.DataFrame, strategies: dict, min_history: int = 30, seed: int = 42, alpha: float = 0.05
) -> pd.DataFrame:
    """
    Corre el backtest walk-forward para varias estrategias y arma una tabla comparativa.

    Prueba principal: media de aciertos contra su distribución exacta bajo azar
    (unilateral, "¿supera al azar?"). Corrección por comparaciones múltiples:
    Bonferroni (umbral alpha / k) y Holm (p-valores ajustados). Sin corrección,
    evaluar varias estrategias sobre el mismo historial produce "ganadores" por azar.
    """
    rows = []
    n_strategies = max(len(strategies), 1)
    bonferroni_alpha = alpha / n_strategies

    for name, fn in strategies.items():
        result = run_backtest(df, fn, name, min_history=min_history, seed=seed)
        stats = result.compare_to_chance()
        p_value = stats.get("p_value_beats_random")
        rows.append(
            {
                "estrategia": name,
                "sorteos_evaluados": stats.get("n_draws"),
                "aciertos_promedio": stats.get("observed_mean_hits"),
                "aciertos_promedio_esperado_azar": stats.get("expected_mean_hits_random"),
                "diferencia_vs_azar": stats.get("delta_vs_random"),
                "ic95_inferior": stats.get("mean_hits_ci95", (None, None))[0],
                "ic95_superior": stats.get("mean_hits_ci95", (None, None))[1],
                "tasa_3+_aciertos_observada": stats.get("observed_rate_3plus"),
                "tasa_3+_aciertos_esperada_azar": stats.get("expected_rate_3plus_random"),
                "p_valor": p_value,
                "alpha_bonferroni": bonferroni_alpha,
                "errores_estrategia": len(result.errors),
                "ventaja_estadisticamente_significativa": stats.get(
                    "statistically_significant_edge_at_0.05"
                ),
                "ventaja_significativa_tras_correccion_bonferroni": (
                    p_value is not None and p_value < bonferroni_alpha
                ),
            }
        )
    out = pd.DataFrame(rows)
    if len(out):
        out["p_valor_holm"] = holm_adjust(out["p_valor"].tolist())
        out["ventaja_significativa_holm"] = out["p_valor_holm"] < alpha
    return out


def evaluate_strategy_evidence(
    df: pd.DataFrame,
    strategy: Strategy,
    strategy_name: str,
    eval_draws: int = 150,
    min_history: int = 30,
    alpha: float = 0.05,
    n_comparisons: int = 1,
    seed: int = 42,
) -> dict:
    """
    Evidencia fuera de muestra para la decisión (usada por final_runner).

    Evalúa la estrategia walk-forward sobre los últimos `eval_draws` sorteos
    (con al menos `min_history` de historial previo) y devuelve si supera al
    azar con alpha corregido por `n_comparisons`.
    """
    if len(df) <= min_history:
        return {
            "significant": False,
            "p_value": None,
            "n_draws": 0,
            "reason": "historial insuficiente",
        }
    start = max(min_history, len(df) - eval_draws)
    result = run_backtest(df, strategy, strategy_name, min_history=start, seed=seed)
    stats = result.compare_to_chance()
    adj_alpha = alpha / max(n_comparisons, 1)
    p = stats["p_value_beats_random"]
    return {
        "strategy": strategy_name,
        "significant": bool(p < adj_alpha),
        "p_value": p,
        "alpha": adj_alpha,
        "n_draws": stats["n_draws"],
        "observed_mean_hits": stats["observed_mean_hits"],
        "expected_mean_hits_random": stats["expected_mean_hits_random"],
        "mean_hits_ci95": stats["mean_hits_ci95"],
    }


def format_comparison_report(comparison_df: pd.DataFrame) -> str:
    """Genera un reporte de texto legible a partir de la tabla comparativa."""
    lines = []
    lines.append("=" * 72)
    lines.append("📊 BACKTEST WALK-FORWARD: ESTRATEGIAS vs AZAR TEÓRICO")
    lines.append("=" * 72)
    lines.append(
        "Metodología: para cada sorteo evaluado, la estrategia solo tuvo\n"
        "acceso a los sorteos ANTERIORES (sin look-ahead). El azar teórico\n"
        "es la distribución hipergeométrica exacta de acertar N números al\n"
        "elegir 6 de 46 sin reposición (valor esperado ≈ {:.3f} aciertos).".format(
            theoretical_mean_hits()
        )
    )
    lines.append("")

    for _, row in comparison_df.iterrows():
        lines.append(f"🔹 Estrategia: {row['estrategia']}")
        lines.append(f"   Sorteos evaluados:            {row['sorteos_evaluados']}")
        lines.append(f"   Aciertos promedio observado:  {row['aciertos_promedio']:.3f}")
        lines.append(
            f"   Aciertos promedio esperado:   {row['aciertos_promedio_esperado_azar']:.3f}"
        )
        lines.append(f"   Diferencia vs azar:           {row['diferencia_vs_azar']:+.3f}")
        if row.get("ic95_inferior") is not None:
            lines.append(
                f"   IC 95 % de la media:          [{row['ic95_inferior']:.3f}, {row['ic95_superior']:.3f}]"
            )
        lines.append(
            f"   p-valor (¿supera al azar?):   {row['p_valor']:.4f}  (prueba exacta de la media)"
        )
        if "p_valor_holm" in row:
            lines.append(f"   p-valor ajustado (Holm):      {row['p_valor_holm']:.4f}")
        lines.append(f"   Umbral Bonferroni (α ajustado): {row['alpha_bonferroni']:.4f}")
        if row["ventaja_significativa_tras_correccion_bonferroni"]:
            veredicto = "⚠️  Ventaja significativa incluso tras corregir por comparaciones múltiples"
        elif row["ventaja_estadisticamente_significativa"]:
            veredicto = (
                "🟡 Significativa sin corrección, pero NO tras Bonferroni: "
                "probablemente falso positivo por testear varias estrategias"
            )
        else:
            veredicto = "✅ Sin evidencia de ventaja sobre el azar (resultado esperado)"
        if row.get("errores_estrategia"):
            veredicto = (
                f"❌ NO CONCLUYENTE: la estrategia falló en {row['errores_estrategia']} sorteos"
            )
        lines.append(f"   Veredicto:                    {veredicto}")
        lines.append("")

    lines.append("-" * 72)
    lines.append(
        "📌 Nota metodológica: incluso si UNA estrategia muestra p<0.05 en UN\n"
        "backtest, evaluar múltiples estrategias aumenta la probabilidad de\n"
        "falsos positivos (problema de comparaciones múltiples). Un resultado\n"
        "'significativo' aislado no es evidencia sólida de capacidad\n"
        "predictiva real sobre un sorteo mecánico independiente."
    )
    lines.append("=" * 72)
    return "\n".join(lines)
