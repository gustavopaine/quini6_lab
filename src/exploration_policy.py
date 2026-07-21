def apply_exploration_policy(ensemble_df, decision_validity, confidence=None):
    """
    Aplica la política de decisión (agresiva o clásica según haya
    'confidence' disponible).

    IMPORTANTE (corrección de doctrina): sin importar qué tan alta sea
    la 'confidence', si el estado del criterio es INVALID, la doctrina
    (ver src/decision_doctrine.py) prohíbe explícitamente cualquier
    acción que no sea ABSTAIN. Antes de esta corrección, la rama de
    confianza agresiva podía devolver EXPLOIT_AGGRESSIVE incluso con
    criterio INVALID, contradiciendo la doctrina declarada del sistema.
    """
    if decision_validity.get("status") == "INVALID":
        return {
            "action": "ABSTAIN",
            "explanation": (
                "Criterio INVALID según decision_validity. La doctrina "
                "prohíbe EXPLOIT/EXPLORE en este estado, sin importar el "
                "valor de 'confidence'. Abstención racional aplicada."
            ),
            "selection": None,
        }

    if confidence is not None:
        if confidence >= 0.5:
            return {
                "action": "EXPLOIT_AGGRESSIVE",
                "explanation": "Alta agresividad en Tradicional. Se emite jugada completa para maximizar aciertos.",
                "selection": ensemble_df["numero"].tolist(),
            }
        elif confidence >= 0.3:
            return {
                "action": "EXPLORE_AGGRESSIVE",
                "explanation": "Agresividad media en Tradicional. Se emite jugada con enfoque en 5-6 aciertos.",
                "selection": ensemble_df["numero"].tolist(),
            }
        else:
            return {
                "action": "ABSTAIN",
                "explanation": "Baja confianza incluso en modo agresivo. Abstención racional.",
                "selection": None,
            }

    # Política original como fallback
    if decision_validity["status"] == "VALID":
        return {
            "action": "EXPLOIT",
            "explanation": "Criterio válido. Se emite jugada completa.",
            "selection": ensemble_df["numero"].tolist(),
        }
    elif decision_validity["status"] == "WEAK_VALID":
        return {
            "action": "EXPLORE",
            "explanation": "Exploración controlada. Criterio parcialmente estable.",
            "selection": ensemble_df["numero"].tolist(),
        }
    else:
        return {
            "action": "ABSTAIN",
            "explanation": "Criterio inválido. Abstención racional aplicada.",
            "selection": None,
        }
