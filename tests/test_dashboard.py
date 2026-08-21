import matplotlib
matplotlib.use("Agg")

import os

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from src.reporting.dashboard import Quini6Dashboard


SAMPLE_DIAG_MODALIDAD = {
    "Tradicional": {"top": [14, 27, 25, 5, 34, 2]},
    "La Segunda": {"top": [8, 37, 44, 26, 16, 35]},
    "Revancha": {"top": [22, 15, 19, 2, 34, 11]},
    "Siempre Sale": {"top": [40, 34, 24, 1, 29, 41]},
}


@pytest.fixture(autouse=True)
def _restore_matplotlib_rcparams():
    """
    Quini6Dashboard.__init__ llama a plt.style.use(...) y sns.set_palette(...),
    que mutan estado global de matplotlib/seaborn para todo el proceso de
    pytest, no solo para el dashboard instanciado. Sin este fixture, un test
    de OTRO archivo que corra después de este y dependa del estilo/paleta
    por default de matplotlib se comportaría distinto según si test_dashboard.py
    ya corrió antes en la misma sesión.
    """
    original_rcparams = plt.rcParams.copy()
    yield
    plt.rcParams.update(original_rcparams)


def test_init_creates_the_output_directory_including_missing_parents(tmp_path):
    target_dir = tmp_path / "nested" / "dashboards"

    Quini6Dashboard(output_dir=str(target_dir))

    assert os.path.isdir(target_dir)


def test_plot_ensemble_composition_creates_png_and_returns_its_path(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))

    result = dashboard.plot_ensemble_composition([5, 12, 23, 34, 41, 45])

    assert os.path.exists(result)
    assert result.endswith(".png")
    assert os.path.dirname(os.path.normpath(result)) == os.path.normpath(str(tmp_path))


def test_plot_ensemble_composition_handles_an_empty_ensemble_without_raising(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))

    result = dashboard.plot_ensemble_composition([])

    assert os.path.exists(result)


def test_plot_stability_timeline_creates_png_and_returns_its_path(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    windowed_ensembles = {5: [1, 2, 3, 4, 5], 10: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}

    result = dashboard.plot_stability_timeline(windowed_ensembles)

    assert os.path.exists(result)
    assert result.endswith(".png")


def test_plot_stability_timeline_returns_none_for_empty_windowed_ensembles(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))

    result = dashboard.plot_stability_timeline({})

    assert result is None


def test_plot_frequency_distribution_creates_png_and_returns_its_path(tmp_path, sample_draws_df):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))

    result = dashboard.plot_frequency_distribution(sample_draws_df)

    assert os.path.exists(result)
    assert result.endswith(".png")


def test_plot_frequency_distribution_handles_an_empty_dataframe_without_raising(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    empty_df = pd.DataFrame(columns=["fecha", "n1", "n2", "n3", "n4", "n5", "n6"])

    result = dashboard.plot_frequency_distribution(empty_df)

    assert os.path.exists(result)


def test_plot_modalidad_comparison_creates_png_and_returns_its_path(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    diag_modalidad = SAMPLE_DIAG_MODALIDAD

    result = dashboard.plot_modalidad_comparison(diag_modalidad)

    assert os.path.exists(result)
    assert result.endswith(".png")


def test_plot_modalidad_comparison_handles_missing_modalidad_keys_without_raising(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    diag_modalidad = {"Tradicional": SAMPLE_DIAG_MODALIDAD["Tradicional"]}

    result = dashboard.plot_modalidad_comparison(diag_modalidad)

    assert os.path.exists(result)


def test_plot_modalidad_comparison_handles_a_modalidad_with_empty_top_list_without_raising(tmp_path):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    diag_modalidad = {**SAMPLE_DIAG_MODALIDAD, "Tradicional": {"top": []}}

    result = dashboard.plot_modalidad_comparison(diag_modalidad)

    assert os.path.exists(result)


def test_generate_complete_dashboard_calls_through_to_ensemble_frequency_and_modalidad(tmp_path, sample_draws_df):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    ensemble_numbers = [5, 12, 23, 34, 41, 45]
    diag_modalidad = SAMPLE_DIAG_MODALIDAD

    result = dashboard.generate_complete_dashboard(
        df_tradicional=sample_draws_df,
        ensemble_numbers=ensemble_numbers,
        diag_modalidad=diag_modalidad,
    )

    assert set(result.keys()) == {"ensemble", "frequency", "modalidad"}
    for path in result.values():
        assert os.path.exists(path)


def test_generate_complete_dashboard_includes_stability_when_windowed_ensembles_present(tmp_path, sample_draws_df):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    ensemble_numbers = [5, 12, 23, 34, 41, 45]
    diag_modalidad = SAMPLE_DIAG_MODALIDAD
    stability_results = {"windowed_ensembles": {5: [1, 2, 3, 4, 5], 10: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}}

    result = dashboard.generate_complete_dashboard(
        df_tradicional=sample_draws_df,
        ensemble_numbers=ensemble_numbers,
        diag_modalidad=diag_modalidad,
        stability_results=stability_results,
    )

    assert set(result.keys()) == {"ensemble", "frequency", "modalidad", "stability"}
    assert os.path.exists(result["stability"])


def test_generate_complete_dashboard_ignores_the_drift_results_parameter(tmp_path, sample_draws_df):
    dashboard = Quini6Dashboard(output_dir=str(tmp_path))
    ensemble_numbers = [5, 12, 23, 34, 41, 45]
    diag_modalidad = SAMPLE_DIAG_MODALIDAD

    result_without_drift = dashboard.generate_complete_dashboard(
        df_tradicional=sample_draws_df,
        ensemble_numbers=ensemble_numbers,
        diag_modalidad=diag_modalidad,
        drift_results=None,
    )
    result_with_garbage_drift = dashboard.generate_complete_dashboard(
        df_tradicional=sample_draws_df,
        ensemble_numbers=ensemble_numbers,
        diag_modalidad=diag_modalidad,
        drift_results="esto no es una estructura de resultados de deriva valida",
    )

    # BUG SOSPECHADO: generate_complete_dashboard documenta drift_results en su
    # docstring ("Resultados de deriva (opcional)") pero el cuerpo del metodo
    # nunca lee ni usa ese parametro -- ni para generar un grafico de deriva
    # ni para condicionar ningun otro comportamiento. Pasar un valor invalido
    # (un string arbitrario en vez de un dict de resultados) no tiene ningun
    # efecto observable: el conjunto de archivos generados es idéntico.
    assert set(result_without_drift.keys()) == set(result_with_garbage_drift.keys())
