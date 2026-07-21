import numpy as np
import pytest

from src.data_loader import load_raw_data, DataValidationError


def test_load_raw_data_returns_expected_columns(raw_csv_path):
    df = load_raw_data(raw_csv_path, modalidad="tradicional")
    assert list(df.columns) == ["fecha", "n1", "n2", "n3", "n4", "n5", "n6"]
    assert len(df) == 3


def test_load_raw_data_parses_numbers_as_int(raw_csv_path):
    df = load_raw_data(raw_csv_path, modalidad="tradicional")
    first_row = df.iloc[0]
    assert first_row["n1"] == 2
    assert first_row["n6"] == 35
    # pandas/numpy devuelven numpy.int64 (no el `int` nativo de Python) al
    # leer una columna entera de un DataFrame. Es el comportamiento
    # esperado, no un error: se acepta cualquier tipo entero (Python o
    # numpy), lo importante es que el valor sea numéricamente correcto.
    assert all(
        isinstance(first_row[c], (int, np.integer))
        for c in ["n1", "n2", "n3", "n4", "n5", "n6"]
    )


def test_load_raw_data_missing_file_raises(tmp_path):
    missing_path = str(tmp_path / "no_existe.csv")
    with pytest.raises(FileNotFoundError):
        load_raw_data(missing_path)


def test_load_raw_data_unknown_modalidad_raises(raw_csv_path):
    with pytest.raises(DataValidationError):
        load_raw_data(raw_csv_path, modalidad="modalidad_inexistente")


def test_load_raw_data_rejects_duplicate_numbers(tmp_path):
    content = (
        "fecha,tradicional\n"
        "2024-01-01,01-01-02-03-04-05\n"  # número repetido -> inválido
    )
    path = tmp_path / "bad.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(DataValidationError):
        load_raw_data(str(path), modalidad="tradicional")


def test_load_raw_data_rejects_out_of_range_numbers(tmp_path):
    content = (
        "fecha,tradicional\n"
        "2024-01-01,01-02-03-04-05-99\n"  # 99 fuera de rango (0-45)
    )
    path = tmp_path / "bad.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(DataValidationError):
        load_raw_data(str(path), modalidad="tradicional")
