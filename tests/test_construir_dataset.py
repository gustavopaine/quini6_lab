"""Tests de herramientas/construir_dataset.py (crudo descargado -> dataset validado)."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

from src.data_loader import load_raw_data, validate_dataset

ROOT = Path(__file__).resolve().parent.parent
OFICIAL = ROOT / "data" / "verificacion" / "extracto_oficial_3405_3430.txt"


def _module():
    spec = importlib.util.spec_from_file_location(
        "construir_dataset", ROOT / "herramientas" / "construir_dataset.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _raw_from_official(tmp_path, corrupt=None, drop=None):
    """Crudo con el mismo formato que la descarga, construido desde el extracto oficial."""
    hist = {
        r["concurso"]: r
        for r in csv.DictReader(open(ROOT / "data/raw/quini6_historico.csv", encoding="utf-8"))
    }
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    lines = ["#{}"]
    from datetime import date

    for line in OFICIAL.read_text(encoding="utf-8").splitlines():
        p = line.split(";")
        n = int(p[0])
        if n == drop:
            continue
        y, m, d = map(int, hist[str(n)]["fecha"].split("-"))
        f = date(y, m, d)
        mods = {
            k: " - ".join(v.split("-"))
            for k, v in zip(
                ["tradicional", "la_segunda", "revancha", "siempre_sale"], p[1:5], strict=True
            )
        }
        if n == corrupt:
            mods["tradicional"] = "01 - 01 - 05 - 09 - 10 - 50"
        g5, p5, g4, p4 = p[6].split("|")
        prem = [
            ["SORTEO TRADICIONAL", "5", g5, "$ " + p5],
            ["SORTEO TRADICIONAL", "4", g4.replace(".", ""), "$ " + p4],
        ]
        title = f"QUINI 6 Sorteo: {n} del {dias[f.weekday()]} {f.day}-{f.month}-{f.year}"
        lines.append(
            json.dumps(
                [n, f.strftime("%d-%m-%Y"), title, mods, "POZO EXTRA", prem], ensure_ascii=False
            )
        )
    path = tmp_path / "crudo.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_build_from_clean_raw_matches_official_and_loads(tmp_path):
    mod = _module()
    out = tmp_path / "out"
    mod.main(str(_raw_from_official(tmp_path)), str(out), str(OFICIAL), "test")
    rep = (out / "calidad_dataset.md").read_text(encoding="utf-8")
    assert "104/104 extracciones" in rep
    assert "52/52" in rep
    assert validate_dataset(str(out / "quini6_historico.csv")).es_valido
    assert len(load_raw_data(str(out / "quini6_historico.csv"))) == 26
    manifest = json.loads((out / "MANIFIESTO.json").read_text(encoding="utf-8"))
    assert manifest["n_concursos"] == 26 and len(manifest["crudo_sha256"]) == 64


def test_build_reports_and_excludes_bad_rows(tmp_path):
    mod = _module()
    out = tmp_path / "out"
    mod.main(
        str(_raw_from_official(tmp_path, corrupt=3426, drop=3421)), str(out), str(OFICIAL), "test"
    )
    rep = (out / "calidad_dataset.md").read_text(encoding="utf-8")
    assert "1: 3421" in rep  # faltante
    assert "números repetidos; fuera de 00-45" in rep
    rows = list(csv.DictReader(open(out / "quini6_historico.csv", encoding="utf-8")))
    assert "3426" not in {r["concurso"] for r in rows} and len(rows) == 24


@pytest.mark.parametrize(
    "text, expected",
    [("$ 1.808.489.088", 1808489088.0), ("$ 6.737.612,50", 6737612.5), ("$ 2.57.2821.792", None)],
)
def test_parse_money(text, expected):
    assert _module().parse_money(text) == expected
