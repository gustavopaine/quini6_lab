import numpy as np
import pandas as pd
import pytest

from src.backtesting import (
    theoretical_hit_distribution,
    theoretical_mean_hits,
    run_backtest,
    run_full_comparison,
    strategy_random,
    strategy_top_frequency,
    TOTAL_NUMBERS,
    NUMBERS_PER_DRAW,
)


def test_theoretical_hit_distribution_sums_to_one():
    dist = theoretical_hit_distribution()
    assert dist["probabilidad"].sum() == pytest.approx(1.0, abs=1e-9)
    assert list(dist["aciertos"]) == list(range(0, NUMBERS_PER_DRAW + 1))


def test_theoretical_mean_hits_matches_hypergeometric_formula():
    # E[hits] = n*K/N para hipergeométrica = 6*6/46
    expected = NUMBERS_PER_DRAW * NUMBERS_PER_DRAW / TOTAL_NUMBERS
    assert theoretical_mean_hits() == pytest.approx(expected, abs=1e-9)


def test_run_backtest_never_uses_future_data(sample_draws_df):
    """
    Verifica la propiedad más importante del backtest: en la iteración i,
    la estrategia solo recibe filas 0..i-1 (nunca la fila i ni posteriores).
    """
    seen_history_lengths = []

    def spy_strategy(history_df):
        seen_history_lengths.append(len(history_df))
        return [0, 1, 2, 3, 4, 5]

    min_history = 5
    run_backtest(sample_draws_df, spy_strategy, "spy", min_history=min_history)

    # Debe haber sido llamado len(df) - min_history veces,
    # con tamaños de historial estrictamente crecientes desde min_history.
    assert seen_history_lengths == list(range(min_history, len(sample_draws_df)))


def test_run_backtest_raises_if_not_enough_history(sample_draws_df):
    with pytest.raises(ValueError):
        run_backtest(sample_draws_df, strategy_top_frequency, "top_freq", min_history=1000)


def test_run_backtest_hits_are_within_valid_range(sample_draws_df):
    result = run_backtest(sample_draws_df, strategy_top_frequency, "top_freq", min_history=5)
    assert all(0 <= h <= NUMBERS_PER_DRAW for h in result.hits_per_draw)
    assert result.n_draws_evaluated == len(sample_draws_df) - 5


def test_random_strategy_returns_six_unique_numbers_in_range():
    rng = np.random.default_rng(0)
    picks = strategy_random(pd.DataFrame(), rng=rng)
    assert len(picks) == NUMBERS_PER_DRAW
    assert len(set(picks)) == NUMBERS_PER_DRAW
    assert all(0 <= p < TOTAL_NUMBERS for p in picks)


def test_run_full_comparison_includes_bonferroni_correction(sample_draws_df):
    strategies = {"top_freq": strategy_top_frequency, "random": strategy_random}
    comparison = run_full_comparison(sample_draws_df, strategies, min_history=5)
    assert "alpha_bonferroni" in comparison.columns
    # alpha ajustado = 0.05 / 2 estrategias
    assert comparison["alpha_bonferroni"].iloc[0] == pytest.approx(0.025)


def test_default_strategies_registry_has_expected_entries():
    from src.backtesting import default_strategies

    strategies = default_strategies()
    expected_names = {
        "aleatoria (control)",
        "top-6 más frecuentes",
        "top-6 menos frecuentes",
        "optimizador agresivo",
        "optimizador cuántico-híbrido",
        "ensemble (frecuencia+recencia+co-ocurrencia)",
    }
    assert expected_names.issubset(set(strategies.keys()))
    assert all(callable(fn) for fn in strategies.values())
