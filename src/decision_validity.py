"""
decision_validity.py

Clasifica el estado del criterio (VALID / WEAK_VALID / INVALID) a partir de
EVIDENCIA ESTADÍSTICA, no de umbrales fijos.

v1.5.0 - La versión anterior comparaba métricas contra umbrales arbitrarios
(MIN_ENTROPY = 3,40, etc.) y una "entropía" que valía siempre 2,303, de modo que
el resultado era INVALID en el 100 % de las corridas, sin relación con los
datos. Ahora:

- INVALID: falta información, o la persistencia del ranking es compatible con
  el azar (p >= alpha), o el backtest fuera de muestra no muestra ventaja.
- WEAK_VALID: la persistencia supera al azar (p < alpha) pero no hay backtest
  que lo respalde (evidencia incompleta: solo se permite explorar).
- VALID: la persistencia supera al azar Y el backtest walk-forward de la
  estrategia supera al azar con su corrección por comparaciones múltiples.

Con un sorteo justo, lo esperable es INVALID casi siempre. Eso es un
resultado correcto, no una falla.
"""

from __future__ import annotations

DEFAULT_ALPHA = 0.05


def _p(stability: dict):
    return (stability or {}).get("persistence_p_value")


def evaluate_decision_validity(
    stability: dict, evidence: dict | None = None, alpha: float = DEFAULT_ALPHA
) -> dict:
    """
    Args:
        stability: métricas de stability_monitor.calculate_stability_metrics.
        evidence: resultado de backtesting.evaluate_strategy_evidence (opcional):
            {"significant": bool, "p_value": float, "alpha": float, ...}.
        alpha: nivel de significación para la persistencia.
    """
    p = _p(stability)
    if p is None:
        return {
            "status": "INVALID",
            "reason": "Información insuficiente para evaluar estabilidad contra el azar",
        }
    if evidence is not None and not evidence.get("significant", False):
        pv = evidence.get("p_value")
        pv_txt = f"p={pv:.3f}" if isinstance(pv, (int, float)) else "sin p-valor"
        return {
            "status": "INVALID",
            "reason": f"El backtest fuera de muestra no muestra ventaja sobre el azar ({pv_txt})",
        }
    if p >= alpha:
        return {
            "status": "INVALID",
            "reason": f"La persistencia del ranking es compatible con el azar (p={p:.3f} >= {alpha})",
        }
    if evidence is None:
        return {
            "status": "WEAK_VALID",
            "reason": f"Persistencia superior al azar (p={p:.3f}) sin backtest que la respalde",
        }
    return {"status": "VALID", "reason": "Persistencia y backtest fuera de muestra superan al azar"}


def calculate_stability_confidence(stability: dict, alpha: float = DEFAULT_ALPHA) -> float:
    """Confianza en [0, 1]: 0 si p >= alpha; crece a medida que p se aleja por debajo de alpha."""
    p = _p(stability)
    if p is None:
        return 0.0
    return float(max(0.0, min(1.0, 1.0 - p / alpha)))
