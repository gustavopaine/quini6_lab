import numpy as np
import pytest

from src.models.statistical_entanglement import (
    calculate_statistical_entanglement,
    find_quantum_correlated_numbers,
)


def test_calculate_statistical_entanglement_returns_46_by_46_matrices(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert data["mutual_information"].shape == (46, 46)
    assert data["cooccurrence"].shape == (46, 46)
    assert data["marginal_probabilities"].shape == (46,)


def test_calculate_statistical_entanglement_index_zero_is_always_unused(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert data["marginal_probabilities"][0] == 0.0
    assert data["cooccurrence"][0].sum() == 0.0
    assert data["mutual_information"][0].sum() == 0.0


def test_calculate_statistical_entanglement_cooccurrence_diagonal_is_always_zero(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert np.all(np.diag(data["cooccurrence"]) == 0)


def test_calculate_statistical_entanglement_cooccurrence_total_matches_pairs_per_draw(
    sample_draws_df,
):
    data = calculate_statistical_entanglement(sample_draws_df)
    pairs_per_draw = 6 * 5 // 2
    assert data["cooccurrence"].sum() == 2 * len(sample_draws_df) * pairs_per_draw


def test_calculate_statistical_entanglement_marginal_probabilities_sum_to_one(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert data["marginal_probabilities"].sum() == pytest.approx(1.0)


def test_calculate_statistical_entanglement_mutual_information_is_symmetric(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    mi = data["mutual_information"]
    assert np.allclose(mi, mi.T)


def test_calculate_statistical_entanglement_is_zero_for_numbers_that_never_co_occurred(
    sample_draws_df,
):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert data["cooccurrence"][1][35] == 0.0
    assert data["mutual_information"][1][35] == 0.0


def test_calculate_statistical_entanglement_is_positive_for_numbers_drawn_together_often(
    sample_draws_df,
):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert data["cooccurrence"][1][2] == 6.0
    assert data["mutual_information"][1][2] > 0.0


def test_find_quantum_correlated_numbers_returns_numbers_that_co_occurred_with_target(
    sample_draws_df,
):
    data = calculate_statistical_entanglement(sample_draws_df)
    correlated = find_quantum_correlated_numbers([1, 2, 3], data, n=3)
    assert correlated == [4, 5, 6]


def test_find_quantum_correlated_numbers_default_n_returns_two_numbers(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    correlated = find_quantum_correlated_numbers([35], data)
    assert len(correlated) == 2
    assert correlated == [36, 37]


def test_find_quantum_correlated_numbers_returns_empty_list_for_empty_target(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    assert find_quantum_correlated_numbers([], data, n=3) == []


def test_find_quantum_correlated_numbers_never_returns_number_zero_as_a_tie_filler(sample_draws_df):
    data = calculate_statistical_entanglement(sample_draws_df)
    correlated = find_quantum_correlated_numbers([35], data, n=10)
    # Corregido (v1.3.0): la función iteraba range(46), un rango que incluye el
    # índice 0, que nunca es un número válido de Quini 6 (los sorteos usan 1-45).
    # Cuando se pedían más resultados que números realmente correlacionados, 0
    # entraba como relleno de empate junto con números válidos como si fuera una
    # sugerencia real. Ahora el candidato itera range(1, 46) y 0 nunca aparece.
    assert 0 not in correlated
    assert correlated == [36, 37, 38, 39, 40, 1, 2, 3, 4, 5]
