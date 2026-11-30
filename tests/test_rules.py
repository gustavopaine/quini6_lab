"""Tests del motor reglamentario (src/rules)."""

from collections import Counter
from itertools import combinations
from math import comb

import numpy as np
import pytest

from src.rules import (
    MODALITY_IDS,
    NUMBERS_PER_DRAW,
    RULESET,
    UNIVERSE_SIZE,
    RuleStatus,
    TicketValidationError,
    count_hits,
    expected_hits,
    hit_probability,
    hit_probability_table,
    hits_variance,
    premio_extra_hits,
    premio_extra_numbers,
    premio_extra_probability,
    prize_tier_for,
    siempre_sale_winning_hits,
    validate_ticket,
)


def test_universe_and_pick_size_match_regulation():
    assert list(RULESET.universe) == list(range(0, 46))
    assert UNIVERSE_SIZE == 46
    assert NUMBERS_PER_DRAW == 6
    assert MODALITY_IDS == ("tradicional", "la_segunda", "revancha", "siempre_sale")


@pytest.mark.parametrize(
    "ticket",
    [
        [1, 2, 3, 4, 5],
        [1, 2, 3, 4, 5, 6, 7],
        [1, 1, 2, 3, 4, 5],
        [0, 1, 2, 3, 4, 46],
        [-1, 1, 2, 3, 4, 5],
    ],
)
def test_validate_ticket_rejects_invalid(ticket):
    with pytest.raises(TicketValidationError):
        validate_ticket(ticket)


def test_validate_ticket_accepts_edges_and_sorts():
    assert validate_ticket([45, 0, 10, 20, 30, 44]) == (0, 10, 20, 30, 44, 45)


def test_count_hits_ignores_order():
    assert count_hits([1, 2, 3, 4, 5, 6], [6, 5, 4, 40, 41, 42]) == 3
    assert count_hits([0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5]) == 6


@pytest.mark.parametrize("modality", ["tradicional", "la_segunda"])
def test_traditional_prize_tiers(modality):
    assert prize_tier_for(modality, 6).name == "Primer premio"
    assert prize_tier_for(modality, 5).name == "Segundo premio"
    assert prize_tier_for(modality, 4).name == "Tercer premio"
    assert prize_tier_for(modality, 3) is None


def test_revancha_only_pays_six():
    assert prize_tier_for("revancha", 6) is not None
    assert prize_tier_for("revancha", 5) is None


def test_siempre_sale_has_no_fixed_tier():
    with pytest.raises(ValueError):
        prize_tier_for("siempre_sale", 6)


@pytest.mark.parametrize(
    "winners, expected",
    [({6: 1, 5: 30}, 6), ({6: 0, 5: 12, 4: 900}, 5), ({4: 3}, 4), ({2: 1}, 2), ({}, None)],
)
def test_siempre_sale_cascades_to_best_tier_with_winners(winners, expected):
    assert siempre_sale_winning_hits(winners) == expected


def test_premio_extra_counts_repeated_numbers_once():
    # Sorteo 3430 (29/11/2026): 16 números únicos entre las tres extracciones.
    draws = {
        "tradicional": [22, 30, 33, 36, 37, 44],
        "la_segunda": [8, 14, 21, 22, 27, 31],
        "revancha": [0, 7, 8, 17, 38, 41],
        "siempre_sale": [3, 6, 8, 38, 39, 43],
    }
    nums = premio_extra_numbers(draws)
    assert len(nums) == 16
    assert 3 not in nums  # Siempre Sale no participa


def test_premio_extra_excludes_six_hit_winners_and_reports_status():
    draws = {
        "tradicional": [1, 2, 3, 4, 5, 6],
        "la_segunda": [7, 8, 9, 10, 11, 12],
        "revancha": [13, 14, 15, 16, 17, 18],
    }
    r = premio_extra_hits([1, 2, 3, 4, 5, 6], draws)
    assert (
        r["aciertos"] == 6 and r["excluida_por_seis_aciertos"] and not r["califica_seis_aciertos"]
    )
    r2 = premio_extra_hits([1, 2, 7, 8, 13, 14], draws)
    assert r2["califica_seis_aciertos"]
    assert r2["estado_regla"] == RuleStatus.PENDIENTE.value


def test_hit_probabilities_are_exact_and_sum_to_one():
    total = comb(46, 6)
    assert total == 9_366_819
    assert hit_probability(6) == pytest.approx(1 / total)
    assert hit_probability(5) == pytest.approx(240 / total)
    assert hit_probability(4) == pytest.approx(11_700 / total)
    assert sum(r["probabilidad"] for r in hit_probability_table()) == pytest.approx(1.0)
    assert hit_probability(7) == 0.0


def test_expected_hits_and_variance_match_enumeration():
    # Enumeración exhaustiva contra un sorteo fijo (C(46,6) combinaciones es
    # demasiado: se usa la fórmula de la distribución por conteo combinatorio).
    dist = {k: comb(6, k) * comb(40, 6 - k) for k in range(7)}
    total = sum(dist.values())
    mean = sum(k * c for k, c in dist.items()) / total
    var = sum((k - mean) ** 2 * c for k, c in dist.items()) / total
    assert expected_hits() == pytest.approx(mean)
    assert hits_variance() == pytest.approx(var)


def test_monte_carlo_agrees_with_exact_distribution():
    rng = np.random.default_rng(12345)
    draw = set(range(6))
    n = 200_000
    hits = Counter(len(draw & set(rng.choice(46, 6, replace=False))) for _ in range(n))
    for k in range(4):
        p = hit_probability(k)
        se = (p * (1 - p) / n) ** 0.5
        assert abs(hits[k] / n - p) < 4 * se


def test_premio_extra_probability():
    assert premio_extra_probability(18) == pytest.approx(comb(18, 6) / comb(46, 6))
    assert premio_extra_probability(5) == 0.0


def test_pending_rules_are_declared():
    assert RULESET.premio_extra_status is RuleStatus.PENDIENTE
    assert len(RULESET.pending_items) >= 3


def test_small_universe_combinatorics_by_enumeration():
    # Verificación por enumeración completa en un universo reducido (10 números, elige 3)
    from dataclasses import replace

    small = replace(RULESET, universe_max=9, numbers_per_draw=3)
    draw = (0, 1, 2)
    counts = Counter(len(set(c) & set(draw)) for c in combinations(range(10), 3))
    total = comb(10, 3)
    for k in range(4):
        assert hit_probability(k, small) == pytest.approx(counts[k] / total)
