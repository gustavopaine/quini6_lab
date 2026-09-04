import pytest

from src.models.recency_model import (
    calculate_last_appearance,
    calculate_recency_scores,
    get_top_recency_numbers,
)


def test_calculate_last_appearance_returns_one_row_per_number_that_was_drawn(sample_draws_df):
    la_df = calculate_last_appearance(sample_draws_df)
    assert list(la_df.columns) == ["numero", "ultima_aparicion", "dias_sin_salir"]
    assert len(la_df) == 40
    assert set(la_df["numero"]) == set(range(1, 41))


def test_calculate_last_appearance_computes_days_since_the_latest_draw_date(sample_draws_df):
    la_df = calculate_last_appearance(sample_draws_df)
    row_1 = la_df[la_df["numero"] == 1].iloc[0]
    assert row_1["dias_sin_salir"] == 4

    row_6 = la_df[la_df["numero"] == 6].iloc[0]
    assert row_6["dias_sin_salir"] == 36

    row_35 = la_df[la_df["numero"] == 35].iloc[0]
    assert row_35["dias_sin_salir"] == 0


def test_calculate_last_appearance_omits_numbers_that_never_appeared(sample_draws_df):
    la_df = calculate_last_appearance(sample_draws_df)
    assert 41 not in la_df["numero"].values
    assert 45 not in la_df["numero"].values


def test_calculate_recency_scores_gives_highest_score_to_number_absent_longest(sample_draws_df):
    rec_df = calculate_recency_scores(sample_draws_df)
    top_row = rec_df.iloc[0]
    assert int(top_row["numero"]) == 6
    assert top_row["recency_score"] == pytest.approx(1.0)
    assert top_row["dias_sin_salir"] == 36


def test_calculate_recency_scores_sorted_descending(sample_draws_df):
    rec_df = calculate_recency_scores(sample_draws_df)
    scores = rec_df["recency_score"].tolist()
    assert scores == sorted(scores, reverse=True)


def test_calculate_recency_scores_decay_factor_zero_collapses_to_binary_scores(sample_draws_df):
    rec_df = calculate_recency_scores(sample_draws_df, decay_factor=0.0)
    scores = set(rec_df["recency_score"].unique().tolist())
    assert scores == {0.0, 1.0}

    scores_for_numbers_absent_since_last_draw = rec_df[rec_df["dias_sin_salir"] == 0][
        "recency_score"
    ]
    assert (scores_for_numbers_absent_since_last_draw == 0.0).all()

    scores_for_numbers_absent_before_last_draw = rec_df[rec_df["dias_sin_salir"] > 0][
        "recency_score"
    ]
    assert (scores_for_numbers_absent_before_last_draw == 1.0).all()


def test_calculate_recency_scores_decay_factor_one_still_ranks_by_days_since_last_seen(
    sample_draws_df,
):
    # Corregido (v1.3.0): decay_factor=1.0 es el límite "sin decaimiento" del
    # docstring (rango válido 0.0-1.0), pero 1.0 ** dias_sin_salir == 1 para
    # cualquier dias_sin_salir, así que la fórmula exponencial (1 - decay_factor
    # ** dias_sin_salir) degeneraba a 0 para todos los números en ese límite,
    # perdiendo toda la señal. Ahora ese caso usa dias_sin_salir directamente
    # como score crudo (antes de normalizar), preservando el orden de recencia.
    rec_df = calculate_recency_scores(sample_draws_df, decay_factor=1.0)
    top_row = rec_df.iloc[0]
    assert int(top_row["numero"]) == 6
    assert top_row["recency_score"] == pytest.approx(1.0)
    assert top_row["dias_sin_salir"] == 36

    scores = rec_df["recency_score"].tolist()
    assert scores == sorted(scores, reverse=True)

    row_35 = rec_df[rec_df["numero"] == 35].iloc[0]
    assert row_35["dias_sin_salir"] == 0
    assert row_35["recency_score"] == pytest.approx(0.0)


def test_get_top_recency_numbers_default_n_returns_six_numbers(sample_draws_df):
    top_numbers = get_top_recency_numbers(sample_draws_df)
    assert len(top_numbers) == 6
    assert top_numbers[0] == 6


def test_get_top_recency_numbers_handles_n_larger_than_distinct_numbers(sample_draws_df):
    top_numbers = get_top_recency_numbers(sample_draws_df, n=100)
    assert len(top_numbers) == 40
    assert set(top_numbers) == set(range(1, 41))
