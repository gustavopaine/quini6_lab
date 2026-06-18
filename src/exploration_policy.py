def apply_exploration_policy(ensemble_df, decision_validity, confidence=None):
    """
    Política agresiva para Tradicional.
    """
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
