import pandas as pd

from src.decision_validity import evaluate_decision_validity
from src.decision_doctrine import get_doctrine, is_action_allowed, explain_state


def _stability(persistence, robustness, entropy, window_overlaps):
    return {
        "persistence_mean": persistence,
        "robustness": robustness,
        "entropy": entropy,
        "window_sensitivity": [{"overlap_with_base": o} for o in window_overlaps],
    }


def test_valid_when_all_thresholds_met():
    stability = _stability(0.9, 0.9, 3.5, [0.9, 0.8, 0.75])
    result = evaluate_decision_validity(pd.DataFrame(), stability, None)
    assert result["status"] == "VALID"


def test_weak_valid_when_window_overlap_low():
    stability = _stability(0.9, 0.9, 3.5, [0.9, 0.5, 0.4])  # overlap mínimo bajo
    result = evaluate_decision_validity(pd.DataFrame(), stability, None)
    assert result["status"] == "WEAK_VALID"


def test_invalid_when_persistence_low():
    stability = _stability(0.5, 0.9, 3.5, [0.9, 0.8, 0.75])
    result = evaluate_decision_validity(pd.DataFrame(), stability, None)
    assert result["status"] == "INVALID"


def test_invalid_when_stability_info_missing():
    result = evaluate_decision_validity(pd.DataFrame(), {}, None)
    assert result["status"] == "INVALID"


def test_doctrine_valid_allows_act_only():
    assert is_action_allowed("VALID", "ACT")
    assert not is_action_allowed("VALID", "EXPLORE")
    assert not is_action_allowed("VALID", "ABSTAIN")


def test_doctrine_weak_valid_allows_explore_only():
    assert is_action_allowed("WEAK_VALID", "EXPLORE")
    assert not is_action_allowed("WEAK_VALID", "ACT")


def test_doctrine_invalid_allows_abstain_only():
    assert is_action_allowed("INVALID", "ABSTAIN")
    assert not is_action_allowed("INVALID", "ACT")
    assert not is_action_allowed("INVALID", "EXPLORE")


def test_doctrine_unknown_state_returns_none_and_denies_everything():
    assert get_doctrine("ESTADO_INEXISTENTE") is None
    assert not is_action_allowed("ESTADO_INEXISTENTE", "ACT")
    assert explain_state("ESTADO_INEXISTENTE") == "Estado doctrinario desconocido."
