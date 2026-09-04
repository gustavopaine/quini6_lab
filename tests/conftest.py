import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

# Permite `import src...` al correr pytest desde cualquier directorio.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def make_stability_metrics(persistence=0.9, robustness=0.85, entropy=3.5, overlaps=(0.8, 0.65)):
    """
    Construye el dict de stability_metrics que decision_validity/decision_memory/
    decision_report consumen (persistence_mean/robustness/entropy/window_sensitivity).
    Compartido para que test_decision_memory.py y test_decision_report.py no
    mantengan cada uno su propia copia del mismo shape.
    """
    return {
        "persistence_mean": persistence,
        "robustness": robustness,
        "entropy": entropy,
        "window_sensitivity": [{"overlap_with_base": o} for o in overlaps],
    }


@pytest.fixture
def sample_draws_df() -> pd.DataFrame:
    """
    DataFrame sintético con formato idéntico al que produce
    src.data_loader.load_raw_data: columnas fecha, n1..n6.
    Pensado para tests rápidos y deterministas (no depende del CSV real).
    """
    rows = [
        ("2024-01-01", 1, 2, 3, 4, 5, 6),
        ("2024-01-05", 1, 2, 3, 4, 5, 7),
        ("2024-01-09", 1, 2, 3, 4, 8, 9),
        ("2024-01-13", 10, 11, 12, 13, 14, 15),
        ("2024-01-17", 1, 2, 3, 16, 17, 18),
        ("2024-01-21", 1, 2, 19, 20, 21, 22),
        ("2024-01-25", 1, 23, 24, 25, 26, 27),
        ("2024-01-29", 28, 29, 30, 31, 32, 33),
        ("2024-02-02", 1, 2, 3, 4, 5, 34),
        ("2024-02-06", 35, 36, 37, 38, 39, 40),
    ]
    df = pd.DataFrame(rows, columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])
    return df


@pytest.fixture
def raw_csv_path(tmp_path) -> str:
    """
    Crea un CSV temporal válido en el formato esperado por data_loader
    (columna por modalidad con números separados por '-').
    """
    content = (
        "fecha,tradicional,la_segunda,revancha,siempre_sale\n"
        "2024-06-16,02-18-22-31-34-35,13-16-34-35-42-43,00-05-07-26-39-41,10-23-34-38-44-45\n"
        "2024-06-20,01-09-27-29-35-36,07-09-13-16-33-36,10-12-20-41-42-43,00-05-08-24-29-35\n"
        "2024-06-24,10-11-12-21-34-39,08-11-20-24-33-41,03-24-31-32-38-41,02-12-13-14-34-38\n"
    )
    path = tmp_path / "quini6_historico.csv"
    path.write_text(content, encoding="utf-8")
    return str(path)


# Usados por shifting_history_df: primera mitad de sorteos restringida a
# 1-15, segunda mitad a 31-45 -- un desplazamiento completo de qué números
# salen, compartido entre test_drift_detector.py y test_stability_monitor.py
# (ambos ejercitan el mismo escenario de deriva contra módulos hermanos).
LOW_SETS = [
    [1, 2, 3, 4, 5, 6],
    [2, 3, 4, 5, 6, 7],
    [1, 3, 5, 7, 9, 11],
    [2, 4, 6, 8, 10, 12],
    [1, 2, 3, 13, 14, 15],
    [3, 4, 5, 6, 7, 8],
    [1, 2, 9, 10, 11, 12],
    [5, 6, 7, 8, 13, 14],
    [1, 4, 7, 10, 13, 15],
    [2, 5, 8, 11, 14, 3],
    [1, 2, 3, 4, 6, 7],
    [3, 5, 7, 9, 11, 13],
    [2, 4, 8, 10, 12, 14],
    [1, 6, 7, 8, 9, 15],
    [2, 3, 5, 10, 11, 12],
]
HIGH_SETS = [
    [31, 32, 33, 34, 35, 36],
    [32, 33, 34, 35, 36, 37],
    [31, 33, 35, 37, 39, 41],
    [32, 34, 36, 38, 40, 42],
    [31, 32, 33, 43, 44, 45],
    [33, 34, 35, 36, 37, 38],
    [31, 32, 39, 40, 41, 42],
    [35, 36, 37, 38, 43, 44],
    [31, 34, 37, 40, 43, 45],
    [32, 35, 38, 41, 44, 33],
    [31, 32, 33, 34, 36, 37],
    [33, 35, 37, 39, 41, 43],
    [32, 34, 38, 40, 42, 44],
    [31, 36, 37, 38, 39, 45],
    [32, 33, 35, 40, 41, 42],
]


@pytest.fixture
def shifting_history_df() -> pd.DataFrame:
    """30 sorteos: primera mitad restringida a 1-15, segunda mitad a 31-45."""
    start = date(2024, 1, 1)
    rows = []
    for i, s in enumerate(LOW_SETS + HIGH_SETS):
        rows.append((str(start + timedelta(days=4 * i)),) + tuple(s))
    return pd.DataFrame(rows, columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])
