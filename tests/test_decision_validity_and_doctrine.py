import pytest

from src.decision_doctrine import explain_state, get_doctrine, is_action_allowed
from src.decision_validity import calculate_stability_confidence, evaluate_decision_validity


def test_invalid_when_persistence_compatible_with_chance():
    r = evaluate_decision_validity({"persistence_p_value": 0.4})
    assert r["status"] == "INVALID" and "compatible con el azar" in r["reason"]


def test_weak_valid_when_persistence_significant_but_no_backtest():
    assert evaluate_decision_validity({"persistence_p_value": 0.01})["status"] == "WEAK_VALID"


def test_valid_only_with_significant_persistence_and_backtest():
    ev = {"significant": True, "p_value": 0.001}
    assert (
        evaluate_decision_validity({"persistence_p_value": 0.01}, evidence=ev)["status"] == "VALID"
    )


def test_backtest_without_edge_forces_invalid_even_with_stable_ranking():
    ev = {"significant": False, "p_value": 0.62}
    r = evaluate_decision_validity({"persistence_p_value": 0.001}, evidence=ev)
    assert r["status"] == "INVALID" and "backtest" in r["reason"]


def test_invalid_when_information_missing():
    assert evaluate_decision_validity({})["status"] == "INVALID"
    assert evaluate_decision_validity(None)["status"] == "INVALID"


@pytest.mark.parametrize(
    "p, expected", [(None, 0.0), (0.5, 0.0), (0.05, 0.0), (0.025, 0.5), (0.0, 1.0)]
)
def test_stability_confidence_scales_with_evidence(p, expected):
    assert calculate_stability_confidence({"persistence_p_value": p}) == pytest.approx(expected)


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
