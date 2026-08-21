import pytest
import pandas as pd
from datetime import date, timedelta

from src.analysis.stability_monitor import (
    calculate_windowed_ensembles,
    calculate_stability_metrics,
    detect_structural_breaks,
    evaluate_stability_status,
    run_advanced_stability_analysis,
)
from src.models.ensemble_model import get_ensemble_recommendation


def test_calculate_windowed_ensembles_returns_one_ensemble_per_window(sample_draws_df):
    result = calculate_windowed_ensembles(sample_draws_df, window_sizes=[5, 10])
    assert set(result.keys()) == {5, 10}
    for ensemble in result.values():
        assert all(0 <= n <= 45 for n in ensemble)
        assert len(ensemble) <= 10


def test_calculate_windowed_ensembles_uses_whole_dataset_when_window_exceeds_length(sample_draws_df):
    result = calculate_windowed_ensembles(sample_draws_df, window_sizes=[50])
    expected = get_ensemble_recommendation(sample_draws_df, n=10)
    assert result[50] == expected


def test_calculate_stability_metrics_full_overlap_gives_max_persistence_and_robustness():
    windowed = {5: [1, 2, 3, 4, 5], 10: [1, 2, 3, 4, 5]}
    result = calculate_stability_metrics(windowed, base_window=5)
    assert result["window_sensitivity"] == [
        {"window": 5, "overlap_with_base": 1.0},
        {"window": 10, "overlap_with_base": 1.0},
    ]
    assert result["persistence_mean"] == pytest.approx(1.0)
    assert result["robustness"] == pytest.approx(1.0)
    assert result["entropy"] == pytest.approx(1.6094379124341003)  # ln(5)


def test_calculate_stability_metrics_partial_overlap_drags_down_persistence_and_robustness():
    windowed = {5: [1, 2, 3], 10: [3, 4, 5]}
    result = calculate_stability_metrics(windowed, base_window=5)
    assert result["persistence_mean"] == pytest.approx((1.0 + 1 / 3) / 2)
    assert result["robustness"] == pytest.approx(1 / 3)


def test_calculate_stability_metrics_falls_back_to_min_window_when_base_missing():
    windowed = {7: [1, 2, 3], 15: [1, 2, 3, 4]}
    result = calculate_stability_metrics(windowed, base_window=30)
    assert result["persistence_mean"] == pytest.approx(1.0)
    assert result["robustness"] == pytest.approx(1.0)
    assert result["entropy"] == pytest.approx(1.0986122886681098)  # ln(3), base = window 7


def test_calculate_stability_metrics_skips_windows_with_empty_ensemble():
    windowed = {5: [1, 2, 3, 4, 5], 10: []}
    result = calculate_stability_metrics(windowed, base_window=5)
    assert result["window_sensitivity"] == [{"window": 5, "overlap_with_base": 1.0}]
    assert result["persistence_mean"] == pytest.approx(1.0)
    assert result["robustness"] == pytest.approx(1.0)


def test_detect_structural_breaks_reports_no_break_with_insufficient_history(sample_draws_df):
    result = detect_structural_breaks(sample_draws_df)
    assert result == {"structural_break_detected": False, "confidence": 0.0}


def test_detect_structural_breaks_detects_break_between_disjoint_halves(shifting_history_df):
    result = detect_structural_breaks(shifting_history_df, sensitivity=0.1)
    assert result["structural_break_detected"] is True
    assert result["confidence"] == pytest.approx(1.0)
    assert result["change_ratio"] == pytest.approx(1.0)
    assert all(n <= 15 for n in result["first_half_ensemble"])
    assert all(n >= 31 for n in result["second_half_ensemble"])


def test_evaluate_stability_status_default_thresholds():
    assert evaluate_stability_status({"persistence_mean": 0.8}) == "STABLE"
    assert evaluate_stability_status({"persistence_mean": 0.5}) == "VOLATILE"
    assert evaluate_stability_status({"persistence_mean": 0.2}) == "UNSTABLE"


def test_evaluate_stability_status_uses_custom_config_thresholds():
    config = {"analysis": {"stability_monitor": {"min_persistence": 0.5}}}
    assert evaluate_stability_status({"persistence_mean": 0.5}, config) == "STABLE"
    assert evaluate_stability_status({"persistence_mean": 0.4}, config) == "VOLATILE"
    assert evaluate_stability_status({"persistence_mean": 0.1}, config) == "UNSTABLE"


def test_run_advanced_stability_analysis_default_config_on_small_dataset_is_stable(sample_draws_df):
    result = run_advanced_stability_analysis(sample_draws_df)
    assert result["stability_status"] == "STABLE"
    assert result["stability_metrics"]["persistence_mean"] == pytest.approx(1.0)
    assert result["structural_analysis"] == {"structural_break_detected": False, "confidence": 0.0}
    assert result["config_used"] == {"window_sizes": [30, 50, 100], "sensitivity": 0.1}


def test_run_advanced_stability_analysis_detects_break_with_custom_config(shifting_history_df):
    config = {
        "analysis": {
            "stability_monitor": {"window_sizes": [10, 20]},
            "drift_detector": {"sensitivity": 0.1},
        }
    }
    result = run_advanced_stability_analysis(shifting_history_df, config)
    assert result["stability_status"] == "STABLE"
    assert result["structural_analysis"]["structural_break_detected"] is True
    assert result["config_used"] == {"window_sizes": [10, 20], "sensitivity": 0.1}
