"""Motor reglamentario del Quini 6: única fuente de verdad sobre las reglas del juego.

Ningún otro módulo debe escribir a mano el universo de números (00-45), la
cantidad de números por apuesta (6) ni las categorías de premios: se importan
de acá. Las reglas no confirmadas contra el reglamento vigente están marcadas
con ``RuleStatus.PENDIENTE`` y el código que las usa lo informa.
"""

from src.rules.ruleset import (
    MAX_NUMBER,
    MIN_NUMBER,
    MODALITIES,
    MODALITY_IDS,
    NUMBERS_PER_DRAW,
    RULESET,
    UNIVERSE,
    UNIVERSE_SIZE,
    Modality,
    PrizeTier,
    RuleSet,
    RuleStatus,
)
from src.rules.engine import (
    TicketValidationError,
    count_hits,
    premio_extra_hits,
    premio_extra_numbers,
    prize_tier_for,
    siempre_sale_winning_hits,
    validate_ticket,
)
from src.rules.probability import (
    expected_hits,
    hit_probability,
    hit_probability_table,
    hits_variance,
    premio_extra_probability,
)

__all__ = [
    "MAX_NUMBER",
    "MIN_NUMBER",
    "MODALITIES",
    "MODALITY_IDS",
    "NUMBERS_PER_DRAW",
    "RULESET",
    "UNIVERSE",
    "UNIVERSE_SIZE",
    "Modality",
    "PrizeTier",
    "RuleSet",
    "RuleStatus",
    "TicketValidationError",
    "count_hits",
    "premio_extra_hits",
    "premio_extra_numbers",
    "prize_tier_for",
    "siempre_sale_winning_hits",
    "validate_ticket",
    "expected_hits",
    "hit_probability",
    "hit_probability_table",
    "hits_variance",
    "premio_extra_probability",
]
