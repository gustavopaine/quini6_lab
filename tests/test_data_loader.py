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


# ---------------------------------------------------------------------------
# validate_dataset: reporte completo de calidad (todas las modalidades)
# ---------------------------------------------------------------------------
from src.data_loader import validate_dataset  # noqa: E402


def _write(tmp_path, body):
    p = tmp_path / "h.csv"
    p.write_text("fecha,tradicional,la_segunda,revancha,siempre_sale,concurso\n" + body)
    return str(p)


def test_validate_dataset_clean_file_is_valid(tmp_path):
    path = _write(
        tmp_path,
        "2026-11-25,07-10-16-34-38-39,01-09-25-32-40-45,03-06-07-10-36-37,21-24-25-32-33-43,3429\n"
        "2026-11-29,22-30-33-36-37-44,08-14-21-22-27-31,00-07-08-17-38-41,03-06-08-38-39-43,3430\n",
    )
    r = validate_dataset(path)
    assert r.es_valido
    assert r.filas_validas_por_modalidad == {
        m: 2 for m in ("tradicional", "la_segunda", "revancha", "siempre_sale")
    }
    assert r.advertencias == []


def test_validate_dataset_reports_every_problem_without_stopping(tmp_path):
    path = _write(
        tmp_path,
        "2024-10-13,02-07-23-25-27-38,08-25-22-25-32-36,13-19-21-23-29-30,04-16-30-34-41-45,1\n"  # 25 repetido
        "2024-10-17,02-07-23-25-27-38,08-25-22-26-32-36,13-19-21-23-29-46,04-16-30-34-41,3\n"  # jueves, 46, 5 números, falta 2
        "2024-10-17,02-07-23-25-27-38,08-25-22-26-32-36,13-19-21-23-29-30,04-16-30-34-41-45,3\n",  # fecha y concurso dup
    )
    r = validate_dataset(path)
    problemas = " | ".join(i.problema for i in r.issues)
    assert not r.es_valido
    assert "números repetidos" in problemas
    assert "fuera de rango" in problemas
    assert "tiene 5 números" in problemas
    assert "fecha duplicada" in problemas
    assert "concurso 3 duplicado" in problemas
    assert "concursos faltantes: 2" in problemas
    assert any(
        i.severidad == "advertencia" and "miércoles/domingo" in i.problema
        for i in r.issues
    )
    assert r.filas_validas_por_modalidad["la_segunda"] == 2


def test_repository_dataset_is_valid_and_verified():
    r = validate_dataset("data/raw/quini6_historico.csv")
    assert r.es_valido, r.resumen()
    # Solo se aceptan advertencias conocidas del histórico real: sorteos de fiestas
    # o feriados fuera de miércoles/domingo, huecos de calendario y concursos no publicados.
    permitidas = ("miércoles/domingo", "hueco de", "concursos faltantes")
    assert all(
        any(p in i.problema for p in permitidas) for i in r.advertencias
    ), r.resumen()


def test_load_raw_data_sorts_numbers_and_dates(tmp_path):
    path = _write(
        tmp_path,
        "2026-11-29,44-30-33-36-37-22,08-14-21-22-27-31,00-07-08-17-38-41,03-06-08-38-39-43,3430\n"
        "2026-11-25,07-10-16-34-38-39,01-09-25-32-40-45,03-06-07-10-36-37,21-24-25-32-33-43,3429\n",
    )
    df = load_raw_data(path, "tradicional")
    assert df["fecha"].tolist() == ["2026-11-25", "2026-11-29"]
    assert df.iloc[1][[f"n{i}" for i in range(1, 7)]].tolist() == [
        22,
        30,
        33,
        36,
        37,
        44,
    ]
