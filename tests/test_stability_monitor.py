"""Tests del monitor de estabilidad (ventanas disjuntas + referencia contra el azar)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from src.analysis.stability_monitor import (
    calculate_stability_metrics,
    calculate_windowed_ensembles,
    detect_structural_breaks,
    disjoint_window_overlaps,
    evaluate_stability_status,
    normalized_entropy,
    run_advanced_stability_analysis,
)


def _history(rows):
    start = date(2020, 1, 1)
    df = pd.DataFrame(rows, columns=["n1", "n2", "n3", "n4", "n5", "n6"])
    df.insert(0, "fecha", [str(start + timedelta(days=3 * i)) for i in range(len(rows))])
    return df


def _random_history(n, seed):
    rng = np.random.default_rng(seed)
    return _history([sorted(rng.choice(46, 6, replace=False)) for _ in range(n)])


def test_entropy_is_real_shannon_entropy_not_a_constant():
    uniform = np.array([[i % 46 for i in range(6 * k, 6 * k + 6)] for k in range(46)])
    assert normalized_entropy(uniform) == pytest.approx(1.0)
    constant = np.array([[1, 2, 3, 4, 5, 6]] * 10)
    assert normalized_entropy(constant) == pytest.approx(np.log(6) / np.log(46))
    # Regresión v1.4: antes valía ln(10) = 2.3026 siempre.
    assert normalized_entropy(constant) != pytest.approx(np.log(10))


def test_windowed_ensembles_one_per_window(sample_draws_df):
    out = calculate_windowed_ensembles(sample_draws_df, (5, 10))
    assert set(out) == {5, 10} and all(len(v) == 10 for v in out.values())


def test_disjoint_windows_skip_when_history_too_short():
    arr = _random_history(50, 1)[["n1", "n2", "n3", "n4", "n5", "n6"]].to_numpy()
    out = disjoint_window_overlaps(arr, (20, 30))
    assert [o["window"] for o in out] == [20]


def test_identical_repeating_pattern_gives_full_overlap_and_low_p_value():
    block = [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 1, 2], [3, 4, 5, 6, 7, 8]]
    df = _history(block * 20)
    m = calculate_stability_metrics(df, window_sizes=(15, 30), n_simulations=30, seed=1)
    assert m["persistence_mean"] == pytest.approx(1.0)
    assert m["persistence_p_value"] < 0.05


def test_random_history_is_compatible_with_chance():
    m = calculate_stability_metrics(
        _random_history(120, 7), window_sizes=(30, 60), n_simulations=40, seed=2
    )
    assert m["persistence_p_value"] >= 0.05
    assert evaluate_stability_status(m) == "COMPATIBLE_WITH_CHANCE"
    assert 0 < m["expected_overlap_random"] < 0.3


def test_metrics_are_reproducible_with_seed():
    df = _random_history(80, 3)
    a = calculate_stability_metrics(df, window_sizes=(20, 40), n_simulations=20, seed=9)
    b = calculate_stability_metrics(df, window_sizes=(20, 40), n_simulations=20, seed=9)
    assert a == b


def test_insufficient_history_reports_missing_p_value(sample_draws_df):
    m = calculate_stability_metrics(sample_draws_df, window_sizes=(30,), n_simulations=10)
    assert m["persistence_p_value"] is None
    assert evaluate_stability_status(m) == "INSUFFICIENT_DATA"


def test_structural_break_detected_on_disjoint_halves(shifting_history_df):
    r = detect_structural_breaks(shifting_history_df, n_permutations=199)
    assert r["structural_break_detected"] is True
    # El ensemble incluye "atrasados" (p. ej. el 00, que nunca sale), así que el
    # cambio descriptivo no es total, pero la mayoría de cada top refleja su mitad.
    assert r["change_ratio"] >= 0.8
    assert sum(1 <= n <= 15 for n in r["first_half_ensemble"]) >= 7
    assert sum(n >= 31 for n in r["second_half_ensemble"]) >= 7


def test_structural_break_insufficient_history(sample_draws_df):
    assert detect_structural_breaks(sample_draws_df)["structural_break_detected"] is False


def test_run_advanced_stability_analysis_reports_config(shifting_history_df):
    cfg = {
        "analysis": {"stability_monitor": {"window_sizes": [10], "n_simulations": 20, "seed": 5}}
    }
    r = run_advanced_stability_analysis(shifting_history_df, cfg)
    assert r["config_used"]["window_sizes"] == [10]
    assert r["stability_status"] in {"STABLE", "COMPATIBLE_WITH_CHANCE", "INSUFFICIENT_DATA"}
    assert r["structural_analysis"]["structural_break_detected"] is True
