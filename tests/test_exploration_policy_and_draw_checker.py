import pandas as pd

from src.exploration_policy import apply_exploration_policy
from src.draw_checker import (
    parse_combinacion,
    compare_sets_with_draw,
    generate_detailed_audit_report,
)


def _ensemble_df():
    return pd.DataFrame({"numero": [1, 2, 3, 4, 5, 6]})


def test_exploration_policy_high_confidence_is_exploit_aggressive():
    result = apply_exploration_policy(_ensemble_df(), {"status": "VALID"}, confidence=0.7)
    assert result["action"] == "EXPLOIT_AGGRESSIVE"
    assert result["selection"] == [1, 2, 3, 4, 5, 6]


def test_exploration_policy_low_confidence_abstains():
    result = apply_exploration_policy(_ensemble_df(), {"status": "VALID"}, confidence=0.1)
    assert result["action"] == "ABSTAIN"
    assert result["selection"] is None


def test_exploration_policy_fallback_without_confidence_uses_doctrine_status():
    result = apply_exploration_policy(_ensemble_df(), {"status": "INVALID"}, confidence=None)
    assert result["action"] == "ABSTAIN"


def test_exploration_policy_invalid_status_forces_abstain_even_with_high_confidence():
    """
    Regresión: el estado doctrinario INVALID debe ganarle a 'confidence',
    incluso si la confianza agresiva sería alta (>= 0.5).
    """
    result = apply_exploration_policy(_ensemble_df(), {"status": "INVALID"}, confidence=0.95)
    assert result["action"] == "ABSTAIN"
    assert result["selection"] is None


def test_exploration_policy_weak_valid_never_escalates_to_act_even_with_high_confidence():
    """
    Regresión: decision_doctrine.py prohíbe explícitamente la acción ACT
    (EXPLOIT/EXPLOIT_AGGRESSIVE) en estado WEAK_VALID -- solo permite
    EXPLORE. Antes de esta corrección, la rama de 'confidence' ignoraba
    el estado (solo miraba si era INVALID) y devolvía EXPLOIT_AGGRESSIVE
    con confianza alta sin importar si el estado era VALID o WEAK_VALID.
    Como las fórmulas de 'confidence' en la práctica siempre valen 1.0
    (piso matemático de 0.5 en ambas), esto significaba que WEAK_VALID
    terminaba siempre en jugada completa, contradiciendo la doctrina.
    """
    result = apply_exploration_policy(_ensemble_df(), {"status": "WEAK_VALID"}, confidence=0.95)
    assert result["action"] == "EXPLORE_AGGRESSIVE"
    assert result["action"] != "EXPLOIT_AGGRESSIVE"


def test_exploration_policy_valid_never_produces_explore_type_action():
    """
    Regresión: decision_doctrine.py prohíbe EXPLORE en estado VALID --
    solo permite ACT. Con confianza media (>=0.3), la variante debe
    seguir siendo del tipo que la doctrina permite (EXPLOIT_AGGRESSIVE),
    nunca EXPLORE_AGGRESSIVE.
    """
    result = apply_exploration_policy(_ensemble_df(), {"status": "VALID"}, confidence=0.4)
    assert result["action"] == "EXPLOIT_AGGRESSIVE"


def test_parse_combinacion_valid_string():
    assert parse_combinacion("02-18-22-31-34-35") == [2, 18, 22, 31, 34, 35]


def test_parse_combinacion_empty_string_returns_empty_list():
    assert parse_combinacion("") == []
    assert parse_combinacion(None) == []


def test_compare_sets_with_draw_counts_hits_correctly():
    sets_to_check = {"mi_seleccion": [1, 2, 3, 40, 41, 42]}
    draw_results = {"tradicional": [1, 2, 3, 4, 5, 6]}
    comparison = compare_sets_with_draw(sets_to_check, draw_results)
    assert comparison["mi_seleccion"]["tradicional"]["aciertos"] == 3
    assert comparison["mi_seleccion"]["tradicional"]["numeros_acertados"] == [1, 2, 3]


def test_compare_sets_with_draw_handles_invalid_draw_length():
    sets_to_check = {"mi_seleccion": [1, 2, 3]}
    draw_results = {"tradicional": [1, 2, 3]}  # menos de 6 -> inválido
    comparison = compare_sets_with_draw(sets_to_check, draw_results)
    assert comparison["mi_seleccion"]["tradicional"]["aciertos"] == 0


def test_generate_detailed_audit_report_includes_disclaimer():
    comparison = {"mi_seleccion": {"tradicional": {"aciertos": 2, "numeros_acertados": [1, 2]}}}
    draw_results = {"tradicional": [1, 2, 3, 4, 5, 6]}
    report = generate_detailed_audit_report(comparison, "2024-01-01", draw_results)
    assert "No implica capacidad predictiva" in report
