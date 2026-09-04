import pytest

from src.models.frequency_model import (
    calculate_frequency_scores,
    get_top_frequency_numbers,
)


def test_calculate_frequency_scores_returns_one_row_per_distinct_number(sample_draws_df):
    freq_df = calculate_frequency_scores(sample_draws_df)
    assert list(freq_df.columns) == ["numero", "frequency_score"]
    assert len(freq_df) == 40
    assert set(freq_df["numero"]) == set(range(1, 41))


def test_calculate_frequency_scores_scores_sum_to_one(sample_draws_df):
    freq_df = calculate_frequency_scores(sample_draws_df)
    assert freq_df["frequency_score"].sum() == pytest.approx(1.0)


def test_calculate_frequency_scores_sorted_descending(sample_draws_df):
    freq_df = calculate_frequency_scores(sample_draws_df)
    scores = freq_df["frequency_score"].tolist()
    assert scores == sorted(scores, reverse=True)


def test_calculate_frequency_scores_ranks_number_1_highest_since_it_appears_in_most_draws(
    sample_draws_df,
):
    freq_df = calculate_frequency_scores(sample_draws_df)
    top_row = freq_df.iloc[0]
    assert int(top_row["numero"]) == 1
    assert top_row["frequency_score"] == pytest.approx(7 / 60)


def test_get_top_frequency_numbers_default_n_returns_six_numbers(sample_draws_df):
    top_numbers = get_top_frequency_numbers(sample_draws_df)
    assert len(top_numbers) == 6


def test_get_top_frequency_numbers_orders_by_descending_frequency(sample_draws_df):
    top_numbers = get_top_frequency_numbers(sample_draws_df, n=5)
    assert top_numbers == [1, 2, 3, 4, 5]


def test_get_top_frequency_numbers_handles_n_larger_than_distinct_numbers(sample_draws_df):
    top_numbers = get_top_frequency_numbers(sample_draws_df, n=100)
    assert len(top_numbers) == 40
    assert set(top_numbers) == set(range(1, 41))
