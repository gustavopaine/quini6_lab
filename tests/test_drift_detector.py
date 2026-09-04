import pytest
import pandas as pd
from datetime import date, timedelta

from src.analysis.drift_detector import (
    calculate_distribution_stats,
    detect_drift_between_periods,
    detect_recent_drift,
    run_comprehensive_drift_analysis,
)
from src.analysis.stability_monitor import detect_structural_breaks


@pytest.fixture
def constant_draws_df() -> pd.DataFrame:
    start = date(2024, 1, 1)
    rows = [(str(start + timedelta(days=i)), 1, 2, 3, 4, 5, 6) for i in range(10)]
    return pd.DataFrame(rows, columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])


def test_calculate_distribution_stats_covers_all_46_numbers_and_matches_draw_count(sample_draws_df):
    result = calculate_distribution_stats(sample_draws_df)
    assert len(result["frequency_distribution"]) == 46
    assert sum(result["frequency_distribution"]) == len(sample_draws_df) * 6
    assert result["total_draws"] == len(sample_draws_df)


def test_calculate_distribution_stats_constant_draws_concentrates_frequency_on_six_numbers(
    constant_draws_df,
):
    result = calculate_distribution_stats(constant_draws_df)
    assert result["unique_numbers"] == 6
    assert result["frequency_distribution"][1:7] == [10] * 6
    assert all(f == 0 for f in result["frequency_distribution"][7:])


def test_detect_drift_between_periods_returns_empty_result_with_insufficient_history(
    sample_draws_df,
):
    result = detect_drift_between_periods(sample_draws_df)
    assert result == {"drift_detected": False, "confidence": 0.0, "metrics": {}}


def test_detect_drift_between_periods_detects_a_complete_shift_in_which_numbers_are_hot(
    shifting_history_df,
):
    result = detect_drift_between_periods(shifting_history_df, sensitivity=0.1)
    structural = detect_structural_breaks(shifting_history_df, sensitivity=0.1)
    assert structural["structural_break_detected"]
    # Corregido (v1.3.0): detect_drift_between_periods comparaba solo la FORMA
    # agregada (media/std/skew/kurtosis) del histograma de 46 frecuencias, no qué
    # números concretos están calientes. Al desplazar todo el conjunto de números
    # activos de 1-15 a 31-45 entre mitades, el histograma conserva la misma forma
    # (mismo conteo por número, solo corrido de posición), así que
    # normalized_difference (la métrica de forma) sigue dando ~0. Se agregó
    # number_level_shift: distancia de variación total entre las distribuciones de
    # frecuencia por número de cada periodo, que sí detecta el desplazamiento
    # completo (soportes disjuntos -> shift = 1.0) y ahora participa en
    # drift_detected/confidence junto con la métrica de forma existente.
    assert result["drift_detected"]
    assert result["normalized_difference"] == pytest.approx(0.0, abs=1e-9)
    assert result["number_level_shift"] == pytest.approx(1.0)
    assert result["confidence"] == pytest.approx(1.0)


def test_detect_recent_drift_uses_whole_dataset_for_both_periods_when_history_too_short(
    sample_draws_df,
):
    result = detect_recent_drift(sample_draws_df)
    assert not result["recent_drift_detected"]
    assert result["confidence"] == pytest.approx(0.0)
    assert result["metrics"]["recent"]["draws"] == len(sample_draws_df)
    assert result["metrics"]["historical"]["draws"] == len(sample_draws_df)


def test_detect_recent_drift_detects_shift_between_small_recent_window_and_larger_history(
    shifting_history_df,
):
    result = detect_recent_drift(
        shifting_history_df, recent_window=10, historical_window=20, sensitivity=0.1
    )
    assert result["recent_drift_detected"]
    assert result["confidence"] == pytest.approx(1.0)
    assert result["normalized_difference"] == pytest.approx(0.37994443653622373)
    assert result["metrics"]["recent"]["draws"] == 10
    assert result["metrics"]["historical"]["draws"] == 20


def test_run_comprehensive_drift_analysis_uses_default_config_when_none_given(sample_draws_df):
    result = run_comprehensive_drift_analysis(sample_draws_df)
    assert not result["overall_drift_detected"]
    assert result["max_confidence"] == pytest.approx(0.0)
    assert result["config_used"] == {
        "sensitivity": 0.1,
        "recent_window": 30,
        "historical_window": 100,
    }


def test_run_comprehensive_drift_analysis_flags_overall_drift_from_period_and_recent_window(
    shifting_history_df,
):
    config = {
        "analysis": {
            "drift_detector": {
                "sensitivity": 0.1,
                "recent_window": 10,
                "historical_window": 20,
            }
        }
    }
    result = run_comprehensive_drift_analysis(shifting_history_df, config)
    # Antes de la corrección de number_level_shift (v1.3.0), period_drift no
    # detectaba este desplazamiento (ver test_detect_drift_between_periods_
    # detects_a_complete_shift_in_which_numbers_are_hot) y el nombre de este test
    # reflejaba que la señal venía únicamente de recent_drift. Corregido
    # drift_detector.py, ambas señales lo detectan ahora.
    assert result["period_drift"]["drift_detected"]
    assert result["recent_drift"]["recent_drift_detected"]
    assert result["overall_drift_detected"]
    assert result["max_confidence"] == pytest.approx(1.0)
