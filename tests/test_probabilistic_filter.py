import numpy as np
import pytest

from src.probabilistic_filter import (
    global_frequencies,
    window_frequencies,
    probabilistic_score,
    select_top_numbers,
    compute_probabilistic_scores,
    TOTAL_NUMBERS,
)


def test_global_frequencies_covers_all_45_numbers(sample_draws_df):
    freq_df = global_frequencies(sample_draws_df)
    assert len(freq_df) == TOTAL_NUMBERS
    assert set(freq_df["numero"]) == set(range(1, TOTAL_NUMBERS + 1))


def test_global_frequencies_counts_and_probabilities_match_total_draws(sample_draws_df):
    freq_df = global_frequencies(sample_draws_df)
    assert freq_df["frecuencia_global"].sum() == len(sample_draws_df) * 6
    assert freq_df["probabilidad_global"].sum() == pytest.approx(1.0)


def test_window_frequencies_uses_only_the_last_n_draws(sample_draws_df):
    window_df = window_frequencies(sample_draws_df, window=3)
    assert window_df["frecuencia_window"].sum() == 3 * 6
    assert window_df["probabilidad_window"].sum() == pytest.approx(1.0)


def test_window_frequencies_with_window_larger_than_dataset_uses_whole_history(sample_draws_df):
    window_df = window_frequencies(sample_draws_df, window=1000)
    global_df = global_frequencies(sample_draws_df)
    assert window_df["frecuencia_window"].sum() == global_df["frecuencia_global"].sum()
    assert list(window_df["frecuencia_window"]) == list(global_df["frecuencia_global"])


def test_window_frequencies_with_zero_window_raises_value_error(sample_draws_df):
    # Corregido (v1.3.0): window_frequencies no validaba window<=0; con window=0,
    # freq.sum() daba 0 y freq.values / freq.sum() producía 0/0, dejando
    # probabilidad_window en NaN silenciosamente (con RuntimeWarning) en vez de un
    # error explícito. "Los últimos 0 sorteos" no tiene una distribución de
    # frecuencia con sentido, así que ahora se rechaza explícitamente.
    with pytest.raises(ValueError, match="window"):
        window_frequencies(sample_draws_df, window=0)


def test_window_frequencies_with_negative_window_raises_value_error(sample_draws_df):
    with pytest.raises(ValueError, match="window"):
        window_frequencies(sample_draws_df, window=-5)


def test_probabilistic_score_merges_and_sorts_descending(sample_draws_df):
    global_df = global_frequencies(sample_draws_df)
    window_df = window_frequencies(sample_draws_df, window=5)

    scored = probabilistic_score(global_df, window_df, alpha=0.6)

    assert len(scored) == TOTAL_NUMBERS
    scores = list(scored["score"])
    assert scores == sorted(scores, reverse=True)


def test_probabilistic_score_alpha_zero_reduces_to_global_probability(sample_draws_df):
    global_df = global_frequencies(sample_draws_df)
    window_df = window_frequencies(sample_draws_df, window=5)

    scored = probabilistic_score(global_df, window_df, alpha=0.0)

    assert np.allclose(scored["score"], scored["probabilidad_global"])


def test_probabilistic_score_alpha_one_reduces_to_window_probability(sample_draws_df):
    global_df = global_frequencies(sample_draws_df)
    window_df = window_frequencies(sample_draws_df, window=5)

    scored = probabilistic_score(global_df, window_df, alpha=1.0)

    assert np.allclose(scored["score"], scored["probabilidad_window"])


def test_select_top_numbers_returns_exactly_k_rows_reindexed_from_zero(sample_draws_df):
    global_df = global_frequencies(sample_draws_df)
    window_df = window_frequencies(sample_draws_df, window=5)
    scored = probabilistic_score(global_df, window_df)

    top = select_top_numbers(scored, k=5)

    assert len(top) == 5
    assert list(top.index) == list(range(5))


def test_select_top_numbers_with_k_larger_than_available_returns_all_rows(sample_draws_df):
    global_df = global_frequencies(sample_draws_df)
    window_df = window_frequencies(sample_draws_df, window=5)
    scored = probabilistic_score(global_df, window_df)

    top = select_top_numbers(scored, k=1000)

    assert len(top) == TOTAL_NUMBERS


def test_compute_probabilistic_scores_runs_full_pipeline_and_respects_top_k(sample_draws_df):
    top_numbers = compute_probabilistic_scores(sample_draws_df, window=5, alpha=0.65, top_k=8)

    assert len(top_numbers) == 8
    assert set(top_numbers.columns) >= {
        "numero",
        "frecuencia_global",
        "probabilidad_global",
        "frecuencia_window",
        "probabilidad_window",
        "score",
    }
    scores = list(top_numbers["score"])
    assert scores == sorted(scores, reverse=True)
