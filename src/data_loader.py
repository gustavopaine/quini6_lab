import os
import pandas as pd
from datetime import datetime

# Configuración básica
MIN_NUMBER = 00
MAX_NUMBER = 45
NUMBERS_PER_DRAW = 6


class DataValidationError(Exception):
    pass


def load_raw_data(filepath: str, modalidad: str = "tradicional") -> pd.DataFrame:
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")

    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    if modalidad not in df.columns:
        raise DataValidationError(
            f"Modalidad '{modalidad}' no encontrada. "
            f"Disponibles: {df.columns.tolist()}"
        )

    # Filtrar filas sin fecha válida
    df = df[df["fecha"].notna()]
    df = df[df["fecha"].str.match(r"\d{4}-\d{2}-\d{2}", na=False)]
    df = normalize_modality(df, modalidad)

    validate_dates(df)
    validate_draws(df)
    return df.reset_index(drop=True)


def normalize_modality(df: pd.DataFrame, modalidad: str) -> pd.DataFrame:
    cleaned = df[modalidad].astype(str).str.replace(" ", "").str.split("-")
    if not cleaned.apply(len).eq(NUMBERS_PER_DRAW).all():
        raise DataValidationError(f"Algún sorteo no tiene {NUMBERS_PER_DRAW} números")
    numbers_df = pd.DataFrame(
        cleaned.tolist(), columns=["n1", "n2", "n3", "n4", "n5", "n6"]
    )
    numbers_df = numbers_df.astype(int)
    return pd.concat([df["fecha"], numbers_df], axis=1)


def validate_draws(df: pd.DataFrame) -> None:
    number_columns = ["n1", "n2", "n3", "n4", "n5", "n6"]
    for idx, row in df.iterrows():
        nums = row[number_columns].tolist()
        if len(set(nums)) != NUMBERS_PER_DRAW:
            raise DataValidationError(
                f"Sorteo {idx} ({row['fecha']}): números duplicados {nums}"
            )
        for n in nums:
            if not (MIN_NUMBER <= n <= MAX_NUMBER):
                raise DataValidationError(
                    f"Sorteo {idx} ({row['fecha']}): número fuera de rango ({n})"
                )


def validate_dates(df: pd.DataFrame) -> None:
    for idx, value in enumerate(df["fecha"]):
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            raise DataValidationError(f"Sorteo {idx}: fecha inválida ({value})")
