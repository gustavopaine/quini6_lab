import pytest

from src.decision_validity import evaluate_decision_validity, calculate_stability_confidence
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
    result = evaluate_decision_validity(stability)
    assert result["status"] == "VALID"


def test_weak_valid_when_window_overlap_low():
    stability = _stability(0.9, 0.9, 3.5, [0.9, 0.5, 0.4])  # overlap mínimo bajo
    result = evaluate_decision_validity(stability)
    assert result["status"] == "WEAK_VALID"


def test_invalid_when_persistence_low():
    stability = _stability(0.5, 0.9, 3.5, [0.9, 0.8, 0.75])
    result = evaluate_decision_validity(stability)
    assert result["status"] == "INVALID"


def test_invalid_when_stability_info_missing():
    result = evaluate_decision_validity({})
    assert result["status"] == "INVALID"


def test_stability_confidence_is_one_when_exactly_at_thresholds():
    """Los 4 umbrales cumplidos justo al límite -> confianza 1.0 exacto."""
    stability = _stability(0.80, 0.80, 3.40, [0.70])
    assert calculate_stability_confidence(stability) == pytest.approx(1.0)


def test_stability_confidence_clips_at_one_when_comfortably_above():
    """Muy por encima de los umbrales -> se recorta a 1.0, no > 1."""
    stability = _stability(0.95, 0.95, 4.0, [0.9, 0.85])
    assert calculate_stability_confidence(stability) == pytest.approx(1.0)


def test_stability_confidence_uses_weakest_link():
    """
    Regresión clave: antes de esta corrección, calculate_aggressive_
    confidence() y calculate_tradicional_confidence_quantum() tenían un
    piso matemático de 0.5 y siempre valían 1.0 con datos reales. Esta
    métrica en cambio SÍ debe poder bajar por debajo de cualquier
    umbral cuando el criterio real es débil: una sola métrica muy por
    debajo de su umbral (acá, window_overlap) debe arrastrar la
    confianza hacia abajo aunque el resto esté muy por encima.
    """
    stability = _stability(0.95, 0.95, 4.0, [0.35])  # 0.35 / 0.70 = 0.5
    assert calculate_stability_confidence(stability) == pytest.approx(0.5)


def test_stability_confidence_varies_with_real_data_unlike_old_formulas():
    """La confianza debe variar con los datos, no quedar pegada en un valor fijo."""
    strong = _stability(0.95, 0.95, 4.0, [0.9])
    weak = _stability(0.40, 0.40, 1.0, [0.1])
    assert calculate_stability_confidence(strong) != calculate_stability_confidence(weak)
    assert calculate_stability_confidence(weak) < calculate_stability_confidence(strong)


def test_stability_confidence_zero_when_info_missing():
    assert calculate_stability_confidence({}) == 0.0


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
