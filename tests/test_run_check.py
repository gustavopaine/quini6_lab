"""
Tests de run_check.py.

No toca el CSV real ni depende del dataset real: `load_raw_data` se
reemplaza con un fake que devuelve `sample_draws_df` (fixture sintética
de tests/conftest.py). El resto del pipeline (train_models,
predict_next_draw, compute_probabilistic_scores) se ejecuta de verdad,
sin mocks, para validar la integración real de run_check.main().
"""

import run_check


def test_main_completes_and_prints_success_markers_with_fake_data_loader(
    monkeypatch, capsys, sample_draws_df
):
    def fake_load_raw_data(path, modalidad):
        return sample_draws_df

    monkeypatch.setattr(run_check, "load_raw_data", fake_load_raw_data)

    run_check.main()

    captured = capsys.readouterr()
    assert "✅ Datos cargados correctamente" in captured.out
    assert "✅ Módulo ML ejecutado correctamente" in captured.out
    assert "✅ Filtro probabilístico ejecutado correctamente" in captured.out
    assert "🎯 Verificación COMPLETA" in captured.out


def test_main_prints_ml_prediction_with_all_six_number_slots(
    monkeypatch, capsys, sample_draws_df
):
    def fake_load_raw_data(path, modalidad):
        return sample_draws_df

    monkeypatch.setattr(run_check, "load_raw_data", fake_load_raw_data)

    run_check.main()

    captured = capsys.readouterr()
    assert "Predicción ML:" in captured.out
    for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
        assert f"'{col}'" in captured.out
