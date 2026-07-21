import pytest

from src.statistical_diagnostics import (
    compute_frequency_table,
    chi_square_uniformity_test,
    wilson_confidence_interval,
    frequency_confidence_intervals,
    TOTAL_NUMBERS,
)


def test_compute_frequency_table_has_all_46_numbers(sample_draws_df):
    freq_df = compute_frequency_table(sample_draws_df)
    assert len(freq_df) == TOTAL_NUMBERS
    assert set(freq_df["numero"]) == set(range(TOTAL_NUMBERS))


def test_compute_frequency_table_total_matches_draws(sample_draws_df):
    freq_df = compute_frequency_table(sample_draws_df)
    # cada sorteo aporta exactamente 6 números
    assert freq_df["frecuencia"].sum() == len(sample_draws_df) * 6


def test_chi_square_uniformity_test_returns_expected_keys(sample_draws_df):
    result = chi_square_uniformity_test(sample_draws_df)
    for key in ("chi2_statistic", "p_value", "compatible_with_uniform_draw", "interpretation"):
        assert key in result


def test_wilson_interval_zero_successes_gives_zero_lower_bound():
    lower, upper = wilson_confidence_interval(0, 100)
    assert lower == pytest.approx(0.0, abs=1e-9)
    assert upper > 0


def test_wilson_interval_widens_with_smaller_sample():
    lower_small, upper_small = wilson_confidence_interval(5, 20)
    lower_large, upper_large = wilson_confidence_interval(50, 200)
    width_small = upper_small - lower_small
    width_large = upper_large - lower_large
    assert width_small > width_large


def test_wilson_interval_handles_zero_n():
    assert wilson_confidence_interval(0, 0) == (0.0, 0.0)


def test_frequency_confidence_intervals_sorted_descending(sample_draws_df):
    ci_df = frequency_confidence_intervals(sample_draws_df)
    proportions = ci_df["proporcion_observada"].tolist()
    assert proportions == sorted(proportions, reverse=True)
