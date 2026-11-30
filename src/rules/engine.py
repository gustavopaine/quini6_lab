"""Cálculos reglamentarios: validación de apuestas, aciertos y categorías de premio."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from src.rules.ruleset import RULESET, PrizeTier, RuleSet


class TicketValidationError(ValueError):
    """Una apuesta o un sorteo no cumple las reglas del juego."""


def validate_ticket(numbers: Iterable[int], ruleset: RuleSet = RULESET) -> tuple[int, ...]:
    """Valida 6 números distintos dentro del universo y devuelve la tupla ordenada."""
    nums = tuple(int(n) for n in numbers)
    if len(nums) != ruleset.numbers_per_draw:
        raise TicketValidationError(
            f"Se esperaban {ruleset.numbers_per_draw} números, hay {len(nums)}: {nums}"
        )
    if len(set(nums)) != len(nums):
        raise TicketValidationError(f"Números repetidos: {nums}")
    fuera = [n for n in nums if n not in ruleset.universe]
    if fuera:
        raise TicketValidationError(
            f"Números fuera de {ruleset.universe_min:02d}-{ruleset.universe_max:02d}: {fuera}"
        )
    return tuple(sorted(nums))


def count_hits(ticket: Iterable[int], draw: Iterable[int]) -> int:
    """Cantidad de números de la apuesta presentes en el sorteo (el orden no importa)."""
    return len(set(validate_ticket(ticket)) & set(validate_ticket(draw)))


def prize_tier_for(modality_id: str, hits: int, ruleset: RuleSet = RULESET) -> PrizeTier | None:
    """Categoría de premio fija para una cantidad de aciertos, o None.

    Para Siempre Sale la categoría depende de los demás apostadores; usar
    ``siempre_sale_winning_hits``.
    """
    modality = ruleset.modality(modality_id)
    if modality.cascading:
        raise ValueError(
            "Siempre Sale no tiene categorías fijas: usar siempre_sale_winning_hits()."
        )
    for tier in modality.prize_tiers:
        if tier.hits == hits:
            return tier
    return None


def siempre_sale_winning_hits(winners_by_hits: Mapping[int, int]) -> int | None:
    """Cantidad de aciertos que cobra en Siempre Sale (Art. 29).

    Recibe cuántas apuestas obtuvieron cada cantidad de aciertos y devuelve la
    mayor cantidad con al menos un ganador. None si no hubo apuestas.
    """
    for hits in range(RULESET.numbers_per_draw, -1, -1):
        if winners_by_hits.get(hits, 0) > 0:
            return hits
    return None


def premio_extra_numbers(
    draws: Mapping[str, Iterable[int]], ruleset: RuleSet = RULESET
) -> tuple[int, ...]:
    """Números únicos del Premio Extra: unión de Tradicional, La Segunda y Revancha (Art. 30).

    Los repetidos se cuentan una sola vez. Lanza KeyError si falta una modalidad.
    """
    union: set[int] = set()
    for mid in ruleset.premio_extra_modalities:
        union |= set(validate_ticket(draws[mid], ruleset))
    return tuple(sorted(union))


def premio_extra_hits(
    ticket: Iterable[int], draws: Mapping[str, Iterable[int]], ruleset: RuleSet = RULESET
) -> dict:
    """Evalúa una apuesta para el Premio Extra.

    Devuelve aciertos sobre el conjunto unido, si quedaría excluida por haber
    acertado 6 en alguna modalidad (regla de 2005, pendiente de validación) y
    si califica. El estado de la regla viaja en el resultado.
    """
    t = set(validate_ticket(ticket, ruleset))
    extra = set(premio_extra_numbers(draws, ruleset))
    six_somewhere = any(
        len(t & set(draws[m])) == ruleset.numbers_per_draw for m in ruleset.premio_extra_modalities
    )
    hits = len(t & extra)
    excluded = ruleset.premio_extra_excludes_six_hit_winners and six_somewhere
    return {
        "aciertos": hits,
        "numeros_unicos": len(extra),
        "excluida_por_seis_aciertos": excluded,
        "califica_seis_aciertos": hits == ruleset.numbers_per_draw and not excluded,
        "estado_regla": ruleset.premio_extra_status.value,
    }
