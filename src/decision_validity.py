"""
decision_validity.py

Evalúa la validez del criterio construido por el sistema.
NO evalúa el azar, evalúa la consistencia interna del proceso.
"""

# ============================
# UMBRALES DOCTRINARIOS
# ============================

MIN_PERSISTENCE = 0.80
MIN_ROBUSTNESS = 0.80
MIN_ENTROPY = 3.40
MIN_WINDOW_OVERLAP = 0.70


# ============================
# EXTRACCIÓN COMPARTIDA DE MÉTRICAS
# ============================


def _extract_stability_values(stability):
    """
    Extrae (persistence, robustness, entropy, min_window_overlap) de un
    dict de métricas de estabilidad, o None si falta información
    suficiente para evaluar.

    Compartido entre evaluate_decision_validity() y
    calculate_stability_confidence() para que ambas usen exactamente
    los mismos datos y el mismo criterio de "información insuficiente"
    -- no dos lecturas ligeramente distintas de las mismas métricas.
    """
    persistence = stability.get("persistence_mean")
    robustness = stability.get("robustness")
    entropy = stability.get("entropy")
    window_df = stability.get("window_sensitivity")

    if persistence is None or robustness is None or entropy is None or window_df is None:
        return None

    # Manejo compatible con ambos formatos (list de dicts o DataFrame).
    if isinstance(window_df, list):
        if not window_df:
            return None
        min_window_overlap = min(item["overlap_with_base"] for item in window_df)
    else:
        if window_df.empty:
            return None
        min_window_overlap = window_df["overlap_with_base"].min()

    return persistence, robustness, entropy, min_window_overlap


# ============================
# FUNCIÓN PRINCIPAL
# ============================


def evaluate_decision_validity(stability):
    """
    Determina el estado del criterio bajo incertidumbre a partir de las
    métricas de estabilidad (persistence, robustness, entropy,
    window_sensitivity).

    Retorna uno de los estados:
    - VALID
    - WEAK_VALID (Opción B)
    - INVALID

    NOTA: esta función antes recibía también 'ensemble_df' y
    'ml_prediction' como parámetros, pero nunca los usaba -- la
    clasificación siempre dependió solo de 'stability'. Se quitaron
    para que la firma no sugiera una influencia que no existía.
    """
    values = _extract_stability_values(stability)
    if values is None:
        return {
            "status": "INVALID",
            "reason": "Información insuficiente para evaluar estabilidad",
        }
    persistence, robustness, entropy, min_window_overlap = values

    # ----------------------------
    # VALID
    # ----------------------------
    if (
        persistence >= MIN_PERSISTENCE
        and robustness >= MIN_ROBUSTNESS
        and entropy >= MIN_ENTROPY
        and min_window_overlap >= MIN_WINDOW_OVERLAP
    ):
        return {
            "status": "VALID",
            "reason": "Criterio estable, robusto y consistente entre escalas",
        }

    # ----------------------------
    # WEAK_VALID (OPCIÓN B)
    # ----------------------------
    if (
        persistence >= MIN_PERSISTENCE
        and robustness >= MIN_ROBUSTNESS
        and entropy >= MIN_ENTROPY
    ):
        return {
            "status": "WEAK_VALID",
            "reason": "Alta estabilidad interna sin convergencia completa entre ventanas",
        }

    # ----------------------------
    # INVALID
    # ----------------------------
    return {
        "status": "INVALID",
        "reason": "Criterio inestable o inconsistente bajo análisis",
    }


def calculate_stability_confidence(stability):
    """
    Confianza derivada de las MISMAS métricas y umbrales que clasifican
    el criterio en evaluate_decision_validity() -- no una fórmula nueva
    ni una heurística ad-hoc de conteos.

    (Reemplaza a calculate_aggressive_confidence() y
    calculate_tradicional_confidence_quantum(), que tenían un piso
    matemático de 0.5 -- por una constante fija sumada en la fórmula --
    y que, verificado empíricamente contra el dataset real en varios
    tamaños de historial, siempre devolvían exactamente 1.0. Nunca
    variaban con los datos, así que el "gradiente de confianza" que
    exploration_policy.py aparentaba usar era inalcanzable en la
    práctica.)

    Para cada una de las 4 métricas, calcula la razón valor/umbral y
    devuelve el mínimo de esas 4 razones (el eslabón más débil),
    recortado a [0, 1] -- el mismo principio "los 4 umbrales a la vez"
    que usa evaluate_decision_validity() para clasificar VALID. Si el
    criterio recién alcanza justo los 4 umbrales, la confianza es 1.0
    (no una constante arbitraria: representa que el criterio cumple
    exactamente su propia definición de validez). Si algún umbral no
    se alcanza, la confianza cae proporcionalmente, y sí puede llegar
    por debajo de cualquier umbral de agresividad en exploration_
    policy.py -- a diferencia de las fórmulas que reemplaza.

    Devuelve 0.0 si falta información suficiente (mismo criterio de
    "insuficiente" que INVALID en evaluate_decision_validity()).
    """
    values = _extract_stability_values(stability)
    if values is None:
        return 0.0
    persistence, robustness, entropy, min_window_overlap = values

    ratios = [
        persistence / MIN_PERSISTENCE,
        robustness / MIN_ROBUSTNESS,
        entropy / MIN_ENTROPY,
        min_window_overlap / MIN_WINDOW_OVERLAP,
    ]
    return max(0.0, min(min(ratios), 1.0))