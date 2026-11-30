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


# ---------------------------------------------------------------------------
# v1.5.0: prueba exacta de la media, Holm, errores registrados, evidencia
# ---------------------------------------------------------------------------

from src.backtesting import (  # noqa: E402
    evaluate_strategy_evidence,
    exact_total_hits_pvalue,
    holm_adjust,
)
from src.rules import expected_hits, hit_probability  # noqa: E402


def _random_df(n, seed):
    import pandas as pd

    rng = np.random.default_rng(seed)
    rows = [sorted(rng.choice(46, 6, replace=False)) for _ in range(n)]
    df = pd.DataFrame(rows, columns=["n1", "n2", "n3", "n4", "n5", "n6"])
    df.insert(0, "fecha", pd.date_range("2020-01-01", periods=n, freq="3D").strftime("%Y-%m-%d"))
    return df


def test_exact_pvalue_single_draw_matches_hypergeometric_tail():
    assert exact_total_hits_pvalue(3, 1) == pytest.approx(
        sum(hit_probability(k) for k in range(3, 7))
    )
    assert exact_total_hits_pvalue(0, 50) == 1.0


def test_exact_pvalue_is_calibrated_under_chance():
    rng = np.random.default_rng(0)
    n, reps = 100, 400
    pmf = [hit_probability(k) for k in range(7)]
    pvals = [
        exact_total_hits_pvalue(int(rng.choice(7, size=n, p=pmf).sum()), n) for _ in range(reps)
    ]
    assert np.mean(np.array(pvals) < 0.05) <= 0.08  # discreta y conservadora: <= alpha aprox.


def test_exact_pvalue_detects_a_real_edge():
    # Una estrategia con 1,2 aciertos promedio en 200 sorteos es extremadamente improbable al azar.
    assert exact_total_hits_pvalue(240, 200) < 1e-6
    assert expected_hits() == pytest.approx(0.7826, abs=1e-4)


def test_holm_adjustment():
    adj = holm_adjust([0.01, 0.04, 0.03])
    assert adj == pytest.approx([0.03, 0.06, 0.06])


def test_strategy_errors_are_recorded_not_hidden(sample_draws_df):
    def broken(history):
        raise RuntimeError("falla")

    r = run_backtest(sample_draws_df, broken, "rota", min_history=5)
    assert len(r.errors) == 5 and all(h == 0 for h in r.hits_per_draw)


def test_invalid_ticket_counts_as_error(sample_draws_df):
    r = run_backtest(sample_draws_df, lambda h: [1, 1, 2, 3, 4, 5], "invalida", min_history=5)
    assert len(r.errors) == 5


def test_no_leakage_strategy_that_returns_last_seen_draw_does_not_win():
    df = _random_df(150, 1)
    last = lambda h: h.iloc[-1][["n1", "n2", "n3", "n4", "n5", "n6"]].tolist()  # noqa: E731
    r = run_backtest(df, last, "ultimo", min_history=30)
    assert abs(np.mean(r.hits_per_draw) - expected_hits()) < 0.25


def test_full_comparison_has_holm_and_ci(sample_draws_df):
    out = run_full_comparison(sample_draws_df, {"azar": strategy_random}, min_history=5)
    assert {"p_valor_holm", "ic95_inferior", "ic95_superior", "errores_estrategia"} <= set(
        out.columns
    )


def test_random_strategy_is_reproducible_with_seed():
    df = _random_df(60, 2)
    a = run_backtest(df, strategy_random, "azar", min_history=10, seed=7).hits_per_draw
    b = run_backtest(df, strategy_random, "azar", min_history=10, seed=7).hits_per_draw
    assert a == b


def test_evaluate_strategy_evidence_on_random_data_is_not_significant():
    from src.backtesting import strategy_top_frequency

    ev = evaluate_strategy_evidence(
        _random_df(120, 3), strategy_top_frequency, "top", eval_draws=80
    )
    assert ev["n_draws"] == 80 and ev["significant"] is False
