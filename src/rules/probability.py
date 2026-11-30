"""Probabilidades exactas (combinatoria) de una apuesta simple de 6 números."""

from __future__ import annotations

from math import comb

from src.rules.ruleset import RULESET, RuleSet


def _total(ruleset: RuleSet) -> int:
    return comb(len(ruleset.universe), ruleset.numbers_per_draw)


def hit_probability(k: int, ruleset: RuleSet = RULESET) -> float:
    """P(k aciertos) con una apuesta de 6 al azar: hipergeométrica exacta."""
    n, p = len(ruleset.universe), ruleset.numbers_per_draw
    if k < 0 or k > p:
        return 0.0
    return comb(p, k) * comb(n - p, p - k) / _total(ruleset)


def hit_probability_table(ruleset: RuleSet = RULESET) -> list[dict]:
    """Tabla completa 0..6 aciertos con probabilidad y '1 en N'."""
    rows = []
    for k in range(ruleset.numbers_per_draw + 1):
        p = hit_probability(k, ruleset)
        rows.append({"aciertos": k, "probabilidad": p, "uno_en": (1 / p) if p else float("inf")})
    return rows


def expected_hits(ruleset: RuleSet = RULESET) -> float:
    n, p = len(ruleset.universe), ruleset.numbers_per_draw
    return p * p / n


def hits_variance(ruleset: RuleSet = RULESET) -> float:
    """Varianza exacta de los aciertos (hipergeométrica)."""
    n, p = len(ruleset.universe), ruleset.numbers_per_draw
    return p * (p / n) * ((n - p) / n) * ((n - p) / (n - 1))


def premio_extra_probability(unique_numbers: int, ruleset: RuleSet = RULESET) -> float:
    """P(los 6 números de la apuesta están entre los `unique_numbers` del Premio Extra)."""
    p = ruleset.numbers_per_draw
    if unique_numbers < p:
        return 0.0
    return comb(unique_numbers, p) / _total(ruleset)
