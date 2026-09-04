import pytest

from src.models.cooccurrence_model import (
    calculate_cooccurrence_matrix,
    generate_cooccurrence_recommendation,
    get_top_cooccurring_numbers,
)


def test_calculate_cooccurrence_matrix_computes_support_confidence_and_lift_for_frequent_pairs(
    sample_draws_df,
):
    data = calculate_cooccurrence_matrix(sample_draws_df, min_support=0.05)

    assert data["total_draws"] == 10
    assert data["min_support"] == 0.05
    assert len(data["rules"]) == 120
    assert data["number_counts"][1] == 7
    assert data["number_counts"][2] == 6
    assert data["number_counts"][6] == 1

    pair_1_2 = next(r for r in data["rules"] if r["pair"] == (1, 2))
    assert pair_1_2["count"] == 6
    assert pair_1_2["support"] == pytest.approx(0.6)
    assert pair_1_2["confidence_1_to_2"] == pytest.approx(6 / 7)
    assert pair_1_2["confidence_2_to_1"] == pytest.approx(1.0)
    assert pair_1_2["lift"] == pytest.approx(0.6 / (0.7 * 0.6))


def test_calculate_cooccurrence_matrix_returns_no_rules_when_min_support_filters_everything(
    sample_draws_df,
):
    data = calculate_cooccurrence_matrix(sample_draws_df, min_support=0.9)

    assert data["rules"] == []
    assert data["total_draws"] == 10
    assert data["number_counts"][1] == 7


def test_get_top_cooccurring_numbers_without_target_ranks_by_aggregated_support(sample_draws_df):
    result = get_top_cooccurring_numbers(sample_draws_df, target_number=None, n=6, min_support=0.05)

    assert result == [1, 2, 3, 4, 5, 6]


def test_get_top_cooccurring_numbers_with_target_returns_its_strongest_associations_first(
    sample_draws_df,
):
    result = get_top_cooccurring_numbers(sample_draws_df, target_number=1, n=5, min_support=0.05)

    assert result == [2, 3, 4, 5, 6]
    assert 1 not in result


def test_get_top_cooccurring_numbers_backfills_with_frequent_numbers_when_associations_run_out(
    sample_draws_df,
):
    result = get_top_cooccurring_numbers(sample_draws_df, target_number=1, n=10, min_support=0.05)

    assert len(result) == 10
    assert result == [2, 3, 4, 5, 6, 7, 8, 9, 16, 17]


def test_get_top_cooccurring_numbers_with_unseen_target_falls_back_entirely_to_frequency(
    sample_draws_df,
):
    result = get_top_cooccurring_numbers(sample_draws_df, target_number=99, n=6, min_support=0.05)

    assert result == [1, 2, 3, 4, 5, 6]


def test_get_top_cooccurring_numbers_backfills_with_frequent_numbers_without_target_when_min_support_filters_everything(
    sample_draws_df,
):
    result = get_top_cooccurring_numbers(sample_draws_df, target_number=None, n=6, min_support=0.9)

    # Corregido (v1.3.0): cuando se filtran todas las reglas por min_support, la
    # rama sin target devolvía directamente [] en lugar de completar con los
    # números más frecuentes (como sí hacía la rama con target_number, ver
    # test_get_top_cooccurring_numbers_with_target_returns_its_strongest_associations_first
    # y su bloque de backfill). El docstring promete "los números con mayor
    # co-ocurrencia general si no se especifica objetivo"; ahora también hace
    # backfill con number_counts cuando no hay reglas suficientes.
    assert result == [1, 2, 3, 4, 5, 6]


def test_get_top_cooccurring_numbers_returns_all_numbers_when_n_exceeds_distinct_numbers_seen(
    sample_draws_df,
):
    result = get_top_cooccurring_numbers(
        sample_draws_df, target_number=None, n=100, min_support=0.05
    )

    assert len(result) == 40
    assert sorted(result) == list(range(1, 41))


def test_generate_cooccurrence_recommendation_anchors_on_most_frequent_number(sample_draws_df):
    result = generate_cooccurrence_recommendation(sample_draws_df, n=6, min_support=0.05)

    assert result == [1, 2, 3, 4, 5, 6]
    assert result[0] == 1


def test_generate_cooccurrence_recommendation_still_includes_anchor_when_min_support_filters_everything(
    sample_draws_df,
):
    result = generate_cooccurrence_recommendation(sample_draws_df, n=6, min_support=0.9)

    assert len(result) == 6
    assert result[0] == 1
