from src.decision_doctrine import get_doctrine


def apply_exploration_policy(ensemble_df, decision_validity, confidence=None):
    """
    Aplica la política de decisión (agresiva o clásica según haya
    'confidence' disponible).

    GOBERNANZA DE DOCTRINA: decision_doctrine.py define, para cada
    estado, un único tipo de acción permitido (VALID -> ACT,
    WEAK_VALID -> EXPLORE, INVALID -> ABSTAIN). 'confidence' NUNCA
    puede escalar más allá de ese techo -- solo puede elegir la
    variante "_AGGRESSIVE" dentro del tipo que la doctrina ya permite,
    o volver la decisión más cautelosa (ABSTAIN si la confianza es
    muy baja).

    IMPORTANTE (corrección de doctrina, segunda parte): antes de esta
    corrección, cuando 'confidence' estaba disponible (como ocurre
    siempre en el pipeline real de final_runner.py) la rama agresiva
    solo miraba si el estado era INVALID -- ignoraba por completo si
    era VALID o WEAK_VALID, y devolvía EXPLOIT_AGGRESSIVE (una acción
    de tipo ACT) con confianza alta en ambos casos. Como las fórmulas
    de 'confidence' (aggressive_tradicional_optimizer.py,
    tradicional_optimizer.py) tienen un piso matemático de 0.5 y en la
    práctica siempre valen 1.0, esto significaba que el estado
    WEAK_VALID -- que la doctrina dice que solo permite EXPLORE, nunca
    ACT -- terminaba siempre en una jugada completa en cada corrida
    real, contradiciendo la doctrina en silencio.
    """
    status = decision_validity.get("status")
    doctrine = get_doctrine(status)

    if doctrine is None or doctrine["allowed_actions"] == ["ABSTAIN"]:
        return {
            "action": "ABSTAIN",
            "explanation": (
                f"Criterio {status} según decision_validity. La doctrina "
                f"prohíbe EXPLOIT/EXPLORE en este estado, sin importar el "
                f"valor de 'confidence'. Abstención racional aplicada."
            ),
            "selection": None,
        }

    # Único tipo de acción que la doctrina permite para este estado.
    ceiling_label = "EXPLOIT" if doctrine["allowed_actions"][0] == "ACT" else "EXPLORE"

    if confidence is not None:
        if confidence >= 0.3:
            return {
                "action": f"{ceiling_label}_AGGRESSIVE",
                "explanation": (
                    f"Confianza agresiva ({confidence:.2f}) dentro de lo que "
                    f"la doctrina permite para el estado {status} "
                    f"({doctrine['allowed_actions'][0]}). Se emite jugada."
                ),
                "selection": ensemble_df["numero"].tolist(),
            }
        return {
            "action": "ABSTAIN",
            "explanation": "Baja confianza incluso en modo agresivo. Abstención racional.",
            "selection": None,
        }

    # Política original como fallback (sin 'confidence' disponible).
    return {
        "action": ceiling_label,
        "explanation": doctrine["description"],
        "selection": ensemble_df["numero"].tolist(),
    }
