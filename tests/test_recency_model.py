"""Tests de recency_model: atraso medido en sorteos, con números nunca vistos incluidos."""

import pandas as pd
import pytest

from src.models.recency_model import (
    calculate_last_appearance,
    calculate_recency_scores,
    get_top_recency_numbers,
)

# sample_draws_df (conftest): 10 sorteos; 0 y 41-45 nunca salen; 6 sale solo en el
# primero; 35-40 salen en el último.


def test_last_appearance_covers_whole_universe(sample_draws_df):
    last = calculate_last_appearance(sample_draws_df)
    assert list(last.columns) == [
        "numero",
        "ultima_aparicion",
        "dias_sin_salir",
        "sorteos_sin_salir",
    ]
    assert last["numero"].tolist() == list(range(46))


def test_never_seen_numbers_get_len_history_and_null_date(sample_draws_df):
    last = calculate_last_appearance(sample_draws_df).set_index("numero")
    for n in (0, 41, 42, 43, 44, 45):
        assert last.loc[n, "sorteos_sin_salir"] == len(sample_draws_df)
        assert pd.isna(last.loc[n, "ultima_aparicion"])


def test_draws_since_last_seen_is_counted_in_draws(sample_draws_df):
    last = calculate_last_appearance(sample_draws_df).set_index("numero")
    assert last.loc[6, "sorteos_sin_salir"] == 9  # solo en el primer sorteo
    assert last.loc[34, "sorteos_sin_salir"] == 1  # penúltimo sorteo
    assert last.loc[40, "sorteos_sin_salir"] == 0  # último sorteo
    assert last.loc[6, "dias_sin_salir"] == 36  # descriptivo, en días calendario


def test_recency_ranking_with_explicit_tie_break(sample_draws_df):
    scores = calculate_recency_scores(sample_draws_df)
    assert scores["numero"].tolist()[:7] == [0, 41, 42, 43, 44, 45, 6]
    assert scores.iloc[0]["recency_score"] == pytest.approx(1.0)
    assert scores["recency_score"].is_monotonic_decreasing


def test_decay_factor_one_uses_raw_draw_counts(sample_draws_df):
    scores = calculate_recency_scores(sample_draws_df, decay_factor=1.0).set_index("numero")
    assert scores.loc[6, "recency_score"] == pytest.approx(9 / 10)
    assert scores.loc[40, "recency_score"] == pytest.approx(0.0)


def test_top_recency_numbers(sample_draws_df):
    assert get_top_recency_numbers(sample_draws_df) == [0, 41, 42, 43, 44, 45]
    assert len(get_top_recency_numbers(sample_draws_df, n=100)) == 46


def test_gaps_in_calendar_do_not_change_draw_based_ranking(sample_draws_df):
    shifted = sample_draws_df.copy()
    fechas = pd.to_datetime(shifted["fecha"])
    fechas.iloc[5:] = fechas.iloc[5:] + pd.Timedelta(days=300)
    shifted["fecha"] = fechas.dt.strftime("%Y-%m-%d")
    assert get_top_recency_numbers(shifted, n=20) == get_top_recency_numbers(sample_draws_df, n=20)


def test_is_deterministic(sample_draws_df):
    assert calculate_recency_scores(sample_draws_df).equals(
        calculate_recency_scores(sample_draws_df)
    )
