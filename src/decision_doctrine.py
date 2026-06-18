"""
decision_doctrine.py

Doctrina formal del sistema de decisión bajo incertidumbre.

Este módulo define:
- Estados del criterio
- Acciones permitidas por estado
- Restricciones explícitas

NO calcula métricas.
NO evalúa resultados.
NO aprende del azar.

Gobierna el comportamiento racional del sistema.
"""

# ============================
# ESTADOS DOCTRINARIOS
# ============================

VALID = "VALID"
WEAK_VALID = "WEAK_VALID"
INVALID = "INVALID"


# ============================
# DOCTRINA DE DECISIÓN
# ============================

DOCTRINE = {
    VALID: {
        "allowed_actions": ["ACT"],
        "forbidden_actions": ["EXPLORE", "ABSTAIN"],
        "description": (
            "Criterio fuerte, estable y consistente. "
            "Se permite acción plena sin exploración adicional."
        ),
    },
    WEAK_VALID: {
        "allowed_actions": ["EXPLORE"],
        "forbidden_actions": ["ACT"],
        "description": (
            "Criterio razonable pero incompleto. "
            "Se permite exploración controlada. "
            "Se prohíbe acción plena."
        ),
    },
    INVALID: {
        "allowed_actions": ["ABSTAIN"],
        "forbidden_actions": ["ACT", "EXPLORE"],
        "description": (
            "Criterio inestable o inconsistente. "
            "La abstención es la única acción racional."
        ),
    },
}


# ============================
# API PÚBLICA
# ============================


def get_doctrine(criterion_state):
    """
    Devuelve la doctrina asociada a un estado del criterio.
    """
    return DOCTRINE.get(criterion_state)


def is_action_allowed(criterion_state, action):
    """
    Verifica si una acción está permitida bajo el estado doctrinario.
    """
    doctrine = get_doctrine(criterion_state)
    if not doctrine:
        return False
    return action in doctrine["allowed_actions"]


def explain_state(criterion_state):
    """
    Devuelve una explicación doctrinaria del estado.
    """
    doctrine = get_doctrine(criterion_state)
    if not doctrine:
        return "Estado doctrinario desconocido."
    return doctrine["description"]
