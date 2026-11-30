"""Definición declarativa y versionada de las reglas del Quini 6.

Fuente base: Reglamento de QUINI-6 de la Caja de Asistencia Social - Lotería de
Santa Fe, actualizado al 24/08/2005 (Res. 134/2001, 045/2003 y 350/2005).
Cada regla indica el artículo de origen y su estado:

- CONFIRMADA: figura en el reglamento base y coincide con fuentes actuales.
- PENDIENTE: puede haber cambiado; requiere el reglamento vigente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class RuleStatus(str, Enum):
    CONFIRMADA = "confirmada"
    PENDIENTE = "pendiente_de_validacion"


@dataclass(frozen=True)
class PrizeTier:
    """Una categoría de premio: cuántos aciertos exige y cómo se llama."""

    hits: int
    name: str
    status: RuleStatus = RuleStatus.CONFIRMADA
    source: str = ""


@dataclass(frozen=True)
class Modality:
    id: str
    name: str
    prize_tiers: tuple[PrizeTier, ...]
    cascading: bool = False  # Siempre Sale: premia la mayor cantidad de aciertos con ganadores
    accumulates_if_vacant: bool = True
    status: RuleStatus = RuleStatus.CONFIRMADA
    source: str = ""
    notes: str = ""


@dataclass(frozen=True)
class RuleSet:
    version: str
    effective_date: str
    source_document: str
    universe_min: int
    universe_max: int
    numbers_per_draw: int
    modalities: tuple[Modality, ...]
    premio_extra_modalities: tuple[str, ...]
    premio_extra_excludes_six_hit_winners: bool
    premio_extra_status: RuleStatus
    pending_items: tuple[str, ...] = field(default_factory=tuple)

    @property
    def universe(self) -> range:
        return range(self.universe_min, self.universe_max + 1)

    def modality(self, modality_id: str) -> Modality:
        for m in self.modalities:
            if m.id == modality_id:
                return m
        raise KeyError(
            f"Modalidad desconocida: {modality_id!r}. Válidas: {[m.id for m in self.modalities]}"
        )


_TRAD_TIERS = (
    PrizeTier(6, "Primer premio", source="Art. 22"),
    PrizeTier(5, "Segundo premio", source="Art. 22"),
    PrizeTier(4, "Tercer premio", source="Art. 22"),
)

RULESET = RuleSet(
    version="2005-08-24",
    effective_date="2005-08-24",
    source_document="Reglamento de QUINI-6, CAS - Lotería de Santa Fe (Res. 134/2001, 045/2003, 350/2005)",
    universe_min=0,
    universe_max=45,
    numbers_per_draw=6,
    modalities=(
        Modality("tradicional", "Tradicional - Primer sorteo", _TRAD_TIERS, source="Arts. 20-23"),
        Modality(
            "la_segunda", "Tradicional - La Segunda del Quini", _TRAD_TIERS, source="Arts. 20-23"
        ),
        Modality(
            "revancha",
            "Revancha",
            (PrizeTier(6, "Premio Revancha", source="Art. 26"),),
            source="Arts. 24-27",
            notes="Requiere participar en Tradicional.",
        ),
        Modality(
            "siempre_sale",
            "Siempre Sale",
            (
                PrizeTier(
                    6,
                    "Premio Siempre Sale (mayor cantidad de aciertos con ganadores)",
                    source="Art. 29",
                ),
            ),
            cascading=True,
            accumulates_if_vacant=False,
            source="Arts. 28-29",
            notes="Si no hay ganadores con 6, se premia 5, y así sucesivamente. Requiere Tradicional y Revancha.",
        ),
    ),
    premio_extra_modalities=("tradicional", "la_segunda", "revancha"),
    premio_extra_excludes_six_hit_winners=True,
    premio_extra_status=RuleStatus.PENDIENTE,
    pending_items=(
        "Premio Extra: segundo premio por 5 aciertos mencionado por fuentes provinciales recientes (no figura en 2005).",
        "Premio Extra: vigencia de la exclusión de quienes acertaron 6 en alguna modalidad (Art. 30, 2005).",
        "Acumulación de vacantes y aporte al Fondo de Reserva (Arts. 23 y 42) en la versión vigente.",
        "Jugadas extraordinarias (séptima bola / premio especial, Art. 23) y sorteos 'Sale o Sale'.",
        "Precios de apuesta y porcentajes de pozo vigentes (necesarios para valor esperado).",
    ),
)

UNIVERSE = RULESET.universe
MIN_NUMBER = RULESET.universe_min
MAX_NUMBER = RULESET.universe_max
UNIVERSE_SIZE = len(UNIVERSE)
NUMBERS_PER_DRAW = RULESET.numbers_per_draw
MODALITIES = RULESET.modalities
MODALITY_IDS = tuple(m.id for m in MODALITIES)
