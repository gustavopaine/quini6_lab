"""Carga y validación del histórico de sorteos.

Dos formas de uso:

- ``load_raw_data(path, modalidad)``: devuelve una modalidad lista para los
  modelos (columnas ``fecha, n1..n6``) y aborta ante el primer dato inválido
  de esa modalidad (comportamiento estricto, compatible con versiones previas).
- ``validate_dataset(path)``: revisa TODAS las modalidades y TODAS las filas
  y devuelve un ``DataQualityReport`` con cada problema encontrado, sin
  corregir nada (toda corrección debe ser explícita y auditable).

Las reglas (rango 00-45, 6 números por extracción) vienen de ``src.rules``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

from src.rules import MAX_NUMBER, MIN_NUMBER, MODALITY_IDS, NUMBERS_PER_DRAW

NUMBER_COLUMNS = [f"n{i}" for i in range(1, NUMBERS_PER_DRAW + 1)]
DRAW_WEEKDAYS = {2, 6}  # miércoles y domingo


class DataValidationError(Exception):
    pass


@dataclass(frozen=True)
class DataIssue:
    fila: int  # número de línea del CSV (1 = encabezado)
    fecha: str
    modalidad: str
    problema: str
    severidad: str  # "error" invalida la fila; "advertencia" no


@dataclass
class DataQualityReport:
    path: str
    n_filas: int
    modalidades: tuple[str, ...]
    fecha_min: str | None = None
    fecha_max: str | None = None
    issues: list[DataIssue] = field(default_factory=list)
    filas_validas_por_modalidad: dict[str, int] = field(default_factory=dict)

    @property
    def errores(self) -> list[DataIssue]:
        return [i for i in self.issues if i.severidad == "error"]

    @property
    def advertencias(self) -> list[DataIssue]:
        return [i for i in self.issues if i.severidad == "advertencia"]

    @property
    def es_valido(self) -> bool:
        return not self.errores

    def resumen(self) -> str:
        lines = [
            f"Dataset: {self.path}",
            f"Filas: {self.n_filas} | Período: {self.fecha_min} a {self.fecha_max}",
            f"Errores: {len(self.errores)} | Advertencias: {len(self.advertencias)}",
        ]
        for m in self.modalidades:
            lines.append(
                f"  {m}: {self.filas_validas_por_modalidad.get(m, 0)} extracciones válidas"
            )
        for i in self.issues[:15]:
            lines.append(f"  [{i.severidad}] línea {i.fila} {i.fecha} {i.modalidad}: {i.problema}")
        if len(self.issues) > 15:
            lines.append(f"  ... y {len(self.issues) - 15} más")
        return "\n".join(lines)


def parse_draw(cell) -> list[int]:
    """Convierte 'NN-NN-NN-NN-NN-NN' en lista de enteros. Lanza ValueError si no se puede."""
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        raise ValueError("celda vacía")
    parts = str(cell).replace(" ", "").split("-")
    return [int(p) for p in parts]


def draw_problems(nums: list[int]) -> list[str]:
    """Problemas reglamentarios de una extracción (lista vacía si es válida)."""
    problems = []
    if len(nums) != NUMBERS_PER_DRAW:
        problems.append(f"tiene {len(nums)} números (se esperan {NUMBERS_PER_DRAW})")
    if len(set(nums)) != len(nums):
        problems.append(f"números repetidos {nums}")
    fuera = [n for n in nums if not (MIN_NUMBER <= n <= MAX_NUMBER)]
    if fuera:
        problems.append(f"fuera de rango {MIN_NUMBER:02d}-{MAX_NUMBER:02d}: {fuera}")
    return problems


def _read_csv(filepath: str) -> pd.DataFrame:
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")
    df = pd.read_csv(filepath, dtype=str)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    if "fecha" not in df.columns:
        raise DataValidationError(f"Falta la columna 'fecha'. Columnas: {df.columns.tolist()}")
    return df


def _parse_date(value) -> date | None:
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_dataset(filepath: str) -> DataQualityReport:
    """Revisa todas las filas y modalidades y devuelve un reporte completo."""
    df = _read_csv(filepath)
    mods = tuple(m for m in MODALITY_IDS if m in df.columns)
    report = DataQualityReport(path=filepath, n_filas=len(df), modalidades=mods)
    fechas: list[date] = []
    valid_counts = {m: 0 for m in mods}

    for idx, row in df.iterrows():
        linea = idx + 2
        f = _parse_date(row["fecha"])
        fstr = str(row["fecha"])
        if f is None:
            report.issues.append(
                DataIssue(linea, fstr, "-", "fecha inválida (formato AAAA-MM-DD)", "error")
            )
        else:
            fechas.append(f)
            if f.weekday() not in DRAW_WEEKDAYS:
                report.issues.append(
                    DataIssue(linea, fstr, "-", "fecha fuera de miércoles/domingo", "advertencia")
                )
        for m in mods:
            try:
                nums = parse_draw(row[m])
            except ValueError as e:
                report.issues.append(DataIssue(linea, fstr, m, f"no se pudo leer: {e}", "error"))
                continue
            probs = draw_problems(nums)
            for p in probs:
                report.issues.append(DataIssue(linea, fstr, m, p, "error"))
            if not probs:
                valid_counts[m] += 1

    if fechas:
        report.fecha_min, report.fecha_max = min(fechas).isoformat(), max(fechas).isoformat()
        dup = pd.Series(fechas)[pd.Series(fechas).duplicated()]
        for d in sorted(set(dup)):
            report.issues.append(DataIssue(0, d.isoformat(), "-", "fecha duplicada", "error"))
        if any(b <= a for a, b in zip(fechas, fechas[1:], strict=False)):
            report.issues.append(
                DataIssue(
                    0, "-", "-", "las filas no están en orden cronológico estricto", "advertencia"
                )
            )
        gaps = [
            (a, b)
            for a, b in zip(sorted(fechas), sorted(fechas)[1:], strict=False)
            if (b - a).days > 8
        ]
        for a, b in gaps:
            report.issues.append(
                DataIssue(
                    0,
                    f"{a.isoformat()}→{b.isoformat()}",
                    "-",
                    f"hueco de {(b - a).days} días",
                    "advertencia",
                )
            )
    if "concurso" in df.columns:
        conc = pd.to_numeric(df["concurso"], errors="coerce")
        if conc.isna().any():
            report.issues.append(DataIssue(0, "-", "-", "hay concursos no numéricos", "error"))
        else:
            c = conc.astype(int)
            for n in sorted(set(c[c.duplicated()])):
                report.issues.append(DataIssue(0, "-", "-", f"concurso {n} duplicado", "error"))
            faltan = sorted(set(range(c.min(), c.max() + 1)) - set(c))
            if faltan:
                muestra = ", ".join(map(str, faltan[:20]))
                report.issues.append(
                    DataIssue(
                        0, "-", "-", f"{len(faltan)} concursos faltantes: {muestra}", "advertencia"
                    )
                )
    report.filas_validas_por_modalidad = valid_counts
    return report


def load_raw_data(filepath: str, modalidad: str = "tradicional") -> pd.DataFrame:
    """Carga una modalidad (fecha, n1..n6), ordenada por fecha, abortando ante cualquier dato inválido."""
    df = _read_csv(filepath)
    if modalidad not in df.columns:
        raise DataValidationError(
            f"Modalidad '{modalidad}' no encontrada. Disponibles: {df.columns.tolist()}"
        )
    df = df[df["fecha"].notna()]
    df = df[df["fecha"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)].reset_index(drop=True)

    validate_dates(df)
    rows = []
    for idx, row in df.iterrows():
        try:
            nums = parse_draw(row[modalidad])
        except ValueError as e:
            raise DataValidationError(
                f"Sorteo {idx} ({row['fecha']}): no se pudo leer '{row[modalidad]}' ({e})"
            ) from e
        probs = draw_problems(nums)
        if probs:
            raise DataValidationError(f"Sorteo {idx} ({row['fecha']}): {'; '.join(probs)}")
        rows.append([row["fecha"], *sorted(nums)])

    out = pd.DataFrame(rows, columns=["fecha", *NUMBER_COLUMNS])
    if out["fecha"].duplicated().any():
        dups = out.loc[out["fecha"].duplicated(), "fecha"].tolist()
        raise DataValidationError(f"Fechas duplicadas: {dups[:5]}")
    out = out.sort_values("fecha", kind="stable").reset_index(drop=True)
    out[NUMBER_COLUMNS] = out[NUMBER_COLUMNS].astype(int)
    return out


def normalize_modality(df: pd.DataFrame, modalidad: str) -> pd.DataFrame:
    """Compatibilidad: separa 'NN-NN-...' de una columna en n1..n6 (sin validar)."""
    cleaned = df[modalidad].astype(str).str.replace(" ", "").str.split("-")
    if not cleaned.apply(len).eq(NUMBERS_PER_DRAW).all():
        raise DataValidationError(f"Algún sorteo no tiene {NUMBERS_PER_DRAW} números")
    numbers_df = pd.DataFrame(cleaned.tolist(), columns=NUMBER_COLUMNS).astype(int)
    return pd.concat([df["fecha"].reset_index(drop=True), numbers_df], axis=1)


def validate_draws(df: pd.DataFrame) -> None:
    for idx, row in df.iterrows():
        nums = row[NUMBER_COLUMNS].astype(int).tolist()
        probs = draw_problems(nums)
        if probs:
            raise DataValidationError(f"Sorteo {idx} ({row['fecha']}): {'; '.join(probs)}")


def validate_dates(df: pd.DataFrame) -> None:
    for idx, value in enumerate(df["fecha"]):
        if _parse_date(value) is None:
            raise DataValidationError(f"Sorteo {idx}: fecha inválida ({value})")
