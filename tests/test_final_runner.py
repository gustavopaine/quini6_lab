import final_runner
from src import draw_checker


def test_final_runner_reuses_draw_checker_parse_combinacion():
    """
    Regresión: final_runner.py tenía su propia copia casi idéntica de
    parse_combinacion(), duplicada con la de src/draw_checker.py (con
    una diferencia menor de implementación -- pd.isna() vs. chequeo por
    truthy -- que no cambiaba el resultado pero sí el riesgo de que
    divergieran si alguien corregía un caso borde en una sin tocar la
    otra). Ahora final_runner.py importa la misma función en vez de
    redefinirla; este test falla si alguien vuelve a duplicarla.
    """
    assert final_runner.parse_combinacion is draw_checker.parse_combinacion


def _write_random_history(path, n=200, seed=11):
    from datetime import date, timedelta

    import numpy as np

    rng = np.random.default_rng(seed)
    d = date(2020, 1, 1)  # miércoles
    lines = ["fecha,tradicional,la_segunda,revancha,siempre_sale,concurso"]
    for i in range(n):
        mods = [
            "-".join(f"{x:02d}" for x in sorted(rng.choice(46, 6, replace=False))) for _ in range(4)
        ]
        lines.append(",".join([d.isoformat(), *mods, str(1000 + i)]))
        d += timedelta(days=4 if d.weekday() == 2 else 3)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_main_non_interactive_end_to_end_abstains_on_random_data(tmp_path, monkeypatch, capsys):
    import final_runner
    from src.decision_memory import DecisionMemory

    csv = tmp_path / "h.csv"
    _write_random_history(csv)
    mem = tmp_path / "mem.json"
    monkeypatch.setattr(
        final_runner, "DecisionMemory", lambda: DecisionMemory(memory_path=str(mem))
    )
    monkeypatch.setattr(
        "builtins.input", lambda *a: (_ for _ in ()).throw(AssertionError("no debe preguntar"))
    )

    final_runner.main(["--csv", str(csv), "--no-interactivo"])
    out = capsys.readouterr().out

    assert "Errores: 0 | Advertencias: 0" in out
    assert "Acción: ABSTAIN" in out
    assert "EJECUCIÓN COMPLETA" in out
    assert mem.exists()


def test_main_exits_when_tradicional_is_invalid(tmp_path):
    import pytest

    import final_runner

    csv = tmp_path / "h.csv"
    csv.write_text(
        "fecha,tradicional,la_segunda,revancha,siempre_sale\n2026-11-29,01-01-02-03-04-05,01-02-03-04-05-06,01-02-03-04-05-06,01-02-03-04-05-06\n",
        encoding="utf-8",
    )
    with pytest.raises(SystemExit):
        final_runner.main(["--csv", str(csv), "--no-interactivo"])


def test_diagnosticar_por_modalidad_skips_invalid_modality(tmp_path):
    import final_runner

    csv = tmp_path / "h.csv"
    _write_random_history(csv, n=30)
    text = csv.read_text().splitlines()
    parts = text[1].split(",")
    parts[2] = "08-25-22-25-32-36"  # La Segunda con el 25 repetido
    text[1] = ",".join(parts)
    csv.write_text("\n".join(text) + "\n")
    diag = final_runner.diagnosticar_por_modalidad(str(csv))
    assert diag["La Segunda"]["top"] == [] and "error" in diag["La Segunda"]
    assert diag["Tradicional"]["n"] == 30 and diag["Tradicional"]["p_value"] is not None
