"""Tests del detector de deriva (prueba de permutación)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.analysis.drift_detector import (
    calculate_distribution_stats,
    detect_drift_between_periods,
    detect_recent_drift,
    run_comprehensive_drift_analysis,
)


def _random_history(n, seed):
    rng = np.random.default_rng(seed)
    start = date(2020, 1, 1)
    rows = [
        (str(start + timedelta(days=3 * i)), *sorted(rng.choice(46, 6, replace=False)))
        for i in range(n)
    ]
    return pd.DataFrame(rows, columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])


@pytest.fixture
def constant_draws_df() -> pd.DataFrame:
    start = date(2024, 1, 1)
    rows = [(str(start + timedelta(days=i)), 1, 2, 3, 4, 5, 6) for i in range(10)]
    return pd.DataFrame(rows, columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])


def test_distribution_stats_cover_universe(sample_draws_df):
    r = calculate_distribution_stats(sample_draws_df)
    assert len(r["frequency_distribution"]) == 46
    assert sum(r["frequency_distribution"]) == len(sample_draws_df) * 6


def test_distribution_stats_constant_draws(constant_draws_df):
    r = calculate_distribution_stats(constant_draws_df)
    assert r["unique_numbers"] == 6
    assert r["frequency_distribution"][1:7] == [10] * 6


def test_period_drift_needs_minimum_history(sample_draws_df):
    r = detect_drift_between_periods(sample_draws_df)
    assert r["drift_detected"] is False and r["p_value"] is None


def test_period_drift_detects_real_shift(shifting_history_df):
    r = detect_drift_between_periods(shifting_history_df, n_permutations=199)
    assert r["drift_detected"]
    assert r["p_value"] == pytest.approx(1 / 200)
    assert r["metrics"]["tvd"] == pytest.approx(1.0)


def test_recent_drift_detects_shift(shifting_history_df):
    r = detect_recent_drift(
        shifting_history_df, recent_window=10, historical_window=20, n_permutations=199
    )
    assert r["recent_drift_detected"]
    assert r["metrics"]["recent"]["draws"] == 10
    assert r["metrics"]["historical"]["draws"] == 20


def test_recent_drift_requires_non_overlapping_history(sample_draws_df):
    r = detect_recent_drift(sample_draws_df, recent_window=30, historical_window=100)
    assert r["recent_drift_detected"] is False and r["p_value"] is None


def test_false_positive_rate_is_controlled_under_fair_draws():
    # Regresión del defecto v1.4: con sorteos uniformes el detector viejo marcaba
    # deriva ~100 % de las veces. Ahora debe rondar alpha.
    alpha = 0.05
    hits = sum(
        detect_drift_between_periods(
            _random_history(120, s), alpha=alpha, n_permutations=199, seed=s
        )["drift_detected"]
        for s in range(60)
    )
    assert hits / 60 <= 0.15


def test_is_reproducible_with_seed():
    df = _random_history(80, 3)
    assert (
        detect_drift_between_periods(df, seed=1)["p_value"]
        == detect_drift_between_periods(df, seed=1)["p_value"]
    )


def test_comprehensive_uses_bonferroni_and_config(shifting_history_df):
    cfg = {
        "analysis": {
            "drift_detector": {
                "alpha": 0.05,
                "recent_window": 10,
                "historical_window": 20,
                "n_permutations": 199,
            }
        }
    }
    r = run_comprehensive_drift_analysis(shifting_history_df, cfg)
    assert r["config_used"]["alpha_por_prueba_bonferroni"] == pytest.approx(0.025)
    assert r["overall_drift_detected"]


def test_comprehensive_defaults_on_small_dataset(sample_draws_df):
    r = run_comprehensive_drift_analysis(sample_draws_df)
    assert r["overall_drift_detected"] is False
    assert r["config_used"]["recent_window"] == 30
