import sys
from pathlib import Path

import pandas as pd
import pytest

# Permite `import src...` al correr pytest desde cualquier directorio.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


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
