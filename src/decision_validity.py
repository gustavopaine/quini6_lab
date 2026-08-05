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

    persistence = stability.get("persistence_mean")
    robustness = stability.get("robustness")
    entropy = stability.get("entropy")
    window_df = stability.get("window_sensitivity")

    # ----------------------------
    # Validaciones mínimas
    # ----------------------------
    if persistence is None or window_df is None:
        return {
            "status": "INVALID",
            "reason": "Información insuficiente para evaluar estabilidad",
        }

    # ----------------------------
    # Manejo compatible con ambos formatos
    # ----------------------------
    if isinstance(window_df, list):
        min_window_overlap = min(item["overlap_with_base"] for item in window_df)
    else:
        min_window_overlap = window_df["overlap_with_base"].min()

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