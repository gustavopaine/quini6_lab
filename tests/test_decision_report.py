import pandas as pd

from src.decision_report import generate_decision_report
from conftest import make_stability_metrics as _stability_metrics


def _ensemble_df(numbers):
    return pd.DataFrame({"numero": numbers, "rank": range(1, len(numbers) + 1)})


def test_report_includes_criterion_status_and_reason():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={
            "status": "VALID",
            "reason": "Criterio estable, robusto y consistente entre escalas",
        },
        exploration_result={
            "action": "ACT",
            "explanation": "Se permite acción plena.",
            "selection": [1, 2, 3, 4, 5, 6],
        },
        stability_metrics=_stability_metrics(),
    )
    assert "Estado: VALID" in report
    assert "Motivo: Criterio estable, robusto y consistente entre escalas" in report


def test_report_includes_stability_metrics_values():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "WEAK_VALID", "reason": "..."},
        exploration_result={
            "action": "EXPLORE",
            "explanation": "...",
            "selection": [1, 2, 3, 4, 5, 6],
        },
        stability_metrics=_stability_metrics(persistence=0.91, robustness=0.83, entropy=3.6),
    )
    assert "Persistencia del ranking (ventanas disjuntas): 0.910" in report
    assert "Entropía normalizada de frecuencias (1 = uniforme): 3.600" in report
    assert "Robustez (peor ventana): 0.830" in report
    assert "p-valor contra el azar: n/d" in report


def test_report_includes_backtest_evidence_when_given():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "INVALID", "reason": "..."},
        exploration_result={"action": "ABSTAIN", "explanation": "...", "selection": None},
        stability_metrics={"persistence_p_value": 0.4},
        evidence={
            "n_draws": 150,
            "observed_mean_hits": 0.8,
            "expected_mean_hits_random": 0.7826,
            "p_value": 0.41,
            "alpha": 0.05,
            "significant": False,
        },
    )
    assert "Sorteos evaluados: 150" in report
    assert "sin ventaja demostrada" in report
    assert "p-valor contra el azar: 0.400" in report


def test_report_lists_only_the_first_six_ensemble_numbers():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([10, 20, 30, 40, 50, 60, 70, 80]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={
            "action": "ACT",
            "explanation": "...",
            "selection": [10, 20, 30, 40, 50, 60],
        },
        stability_metrics=_stability_metrics(),
    )
    assert "10, 20, 30, 40, 50, 60" in report
    assert "70" not in report
    assert "80" not in report


def test_report_includes_policy_action_and_explanation():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "INVALID", "reason": "..."},
        exploration_result={
            "action": "ABSTAIN",
            "explanation": "Baja confianza incluso en modo agresivo.",
            "selection": None,
        },
        stability_metrics=_stability_metrics(),
    )
    assert "Acción: ABSTAIN" in report
    assert "Explicación: Baja confianza incluso en modo agresivo." in report


def test_report_includes_selection_line_and_states_play_emitted_when_selection_present():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "WEAK_VALID", "reason": "..."},
        exploration_result={
            "action": "EXPLORE",
            "explanation": "...",
            "selection": [1, 2, 3, 4, 5, 6],
        },
        stability_metrics=_stability_metrics(),
    )
    assert "Selección aplicada: 1, 2, 3, 4, 5, 6" in report
    assert "Se emite jugada bajo política de exploración controlada." in report
    assert "No se emite jugada (abstención racional)." not in report


def test_report_omits_selection_line_and_states_abstention_when_selection_is_none():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "INVALID", "reason": "..."},
        exploration_result={"action": "ABSTAIN", "explanation": "...", "selection": None},
        stability_metrics=_stability_metrics(),
    )
    assert "Selección aplicada" not in report
    assert "No se emite jugada (abstención racional)." in report


def test_report_does_not_treat_empty_selection_list_as_abstention_when_action_is_not_abstain():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "WEAK_VALID", "reason": "..."},
        exploration_result={"action": "EXPLORE", "explanation": "...", "selection": []},
        stability_metrics=_stability_metrics(),
    )
    # Regresión: antes, "DECISIÓN FINAL" y "Selección aplicada" se decidían
    # con `if exploration_result.get("selection")` (chequeo de verdad), que
    # trata None y [] igual de "falsy" -- una selection=[] junto a una
    # acción que no es ABSTAIN hacía que el informe dijera "abstención
    # racional" pese a que "Acción:" decía otra cosa. Ahora el chequeo es
    # `is not None`, que distingue "no hay selección porque hubo ABSTAIN"
    # de "hay una selección (aunque sea vacía) porque no hubo ABSTAIN".
    # exploration_policy.py no produce hoy esta combinación en la práctica
    # (solo devuelve selection=None junto con action="ABSTAIN", o una lista
    # no vacía junto con cualquier otra acción) -- este test fija el
    # comportamiento correcto por si ese contrato cambiara en el futuro.
    assert "Acción: EXPLORE" in report
    assert "No se emite jugada (abstención racional)." not in report
    assert "Se emite jugada bajo política de exploración controlada." in report
    # La sección de combinación también sigue el mismo criterio: al no
    # haber ABSTAIN, se muestra igual que con cualquier otra jugada.
    assert "COMBINACIÓN GENERADA" in report


def test_report_includes_modalidad_diagnostics_section_when_provided():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={"action": "ACT", "explanation": "...", "selection": [1, 2, 3, 4, 5, 6]},
        stability_metrics=_stability_metrics(),
        dataset_diagnostics_by_modalidad={
            "tradicional": {"top": [1, 2, 3], "bottom": [43, 44, 45]},
            "revancha": {"top": [4, 5, 6], "bottom": [40, 41, 42]},
        },
    )
    assert "DIAGNÓSTICO HISTÓRICO POR MODALIDAD" in report
    assert "Tradicional" in report
    assert "Más salidores: 1, 2, 3" in report
    assert "Menos salidores: 43, 44, 45" in report
    assert "Revancha" in report


def test_report_omits_modalidad_diagnostics_section_when_not_provided():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={"action": "ACT", "explanation": "...", "selection": [1, 2, 3, 4, 5, 6]},
        stability_metrics=_stability_metrics(),
    )
    assert "DIAGNÓSTICO HISTÓRICO POR MODALIDAD" not in report


def test_report_section_numbers_shift_when_modalidad_diagnostics_are_present():
    with_diagnostics = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={"action": "ACT", "explanation": "...", "selection": [1, 2, 3, 4, 5, 6]},
        stability_metrics=_stability_metrics(),
        dataset_diagnostics_by_modalidad={"tradicional": {"top": [1], "bottom": [2]}},
    )
    without_diagnostics = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={"action": "ACT", "explanation": "...", "selection": [1, 2, 3, 4, 5, 6]},
        stability_metrics=_stability_metrics(),
    )
    assert "5️⃣ POLÍTICA DE DECISIÓN APLICADA" in with_diagnostics
    assert "4️⃣ POLÍTICA DE DECISIÓN APLICADA" in without_diagnostics
    assert "7️⃣ ADVERTENCIA SOBRE EL AZAR" in with_diagnostics
    assert "6️⃣ ADVERTENCIA SOBRE EL AZAR" in without_diagnostics


def test_report_combination_section_labels_the_primary_strategy_when_provided():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={
            "action": "EXPLOIT_AGGRESSIVE",
            "explanation": "...",
            "selection": [1, 2, 3, 4, 5, 6],
        },
        stability_metrics=_stability_metrics(),
        strategy_used="aggressive_tradicional_optimizer",
    )
    assert "3️⃣ COMBINACIÓN GENERADA" in report
    assert "Números generados por: aggressive_tradicional_optimizer" in report


def test_report_combination_section_labels_the_fallback_strategy_when_provided():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "WEAK_VALID", "reason": "..."},
        exploration_result={
            "action": "EXPLORE_AGGRESSIVE",
            "explanation": "...",
            "selection": [1, 2, 3, 4, 5, 6],
        },
        stability_metrics=_stability_metrics(),
        strategy_used="tradicional_optimizer (cuántico-híbrido, fallback)",
    )
    assert "3️⃣ COMBINACIÓN GENERADA" in report
    assert "Números generados por: tradicional_optimizer (cuántico-híbrido, fallback)" in report


def test_report_omits_combination_section_and_keeps_sequential_numbering_on_abstention():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "INVALID", "reason": "..."},
        exploration_result={"action": "ABSTAIN", "explanation": "...", "selection": None},
        stability_metrics=_stability_metrics(),
        dataset_diagnostics_by_modalidad={"tradicional": {"top": [1], "bottom": [2]}},
        strategy_used="aggressive_tradicional_optimizer",
    )
    assert "COMBINACIÓN GENERADA" not in report
    assert "Números generados por" not in report
    # Sin la sección de combinación, el diagnóstico pasa a ocupar el
    # número 3 -- la numeración no deja un hueco donde iba la sección
    # que se salteó.
    assert "3️⃣ DIAGNÓSTICO HISTÓRICO POR MODALIDAD" in report
    assert "4️⃣ POLÍTICA DE DECISIÓN APLICADA" in report
    assert "5️⃣ DECISIÓN FINAL" in report
    assert "6️⃣ ADVERTENCIA SOBRE EL AZAR" in report


def test_report_always_includes_the_no_prediction_disclaimer():
    for diagnostics in (None, {"tradicional": {"top": [1], "bottom": [2]}}):
        report = generate_decision_report(
            ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
            decision_validity={"status": "VALID", "reason": "..."},
            exploration_result={
                "action": "ACT",
                "explanation": "...",
                "selection": [1, 2, 3, 4, 5, 6],
            },
            stability_metrics=_stability_metrics(),
            dataset_diagnostics_by_modalidad=diagnostics,
        )
        assert "ADVERTENCIA SOBRE EL AZAR" in report
        assert (
            "Este sistema no predice resultados futuros. "
            "Administra información histórica para construir criterios "
            "bajo incertidumbre. El azar permanece como componente dominante "
            "del proceso."
        ) in report


def test_report_includes_a_datetime_header():
    report = generate_decision_report(
        ensemble_df=_ensemble_df([1, 2, 3, 4, 5, 6]),
        decision_validity={"status": "VALID", "reason": "..."},
        exploration_result={"action": "ACT", "explanation": "...", "selection": [1, 2, 3, 4, 5, 6]},
        stability_metrics=_stability_metrics(),
    )
    assert "Fecha y hora:" in report
    assert "INFORME DE DECISIÓN BAJO INCERTIDUMBRE" in report
