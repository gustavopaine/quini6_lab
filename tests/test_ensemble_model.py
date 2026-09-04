import pytest

from src.models.ensemble_model import (
    analyze_ensemble_composition,
    calculate_ensemble_scores,
    get_ensemble_recommendation,
)
from src.models.recency_model import get_top_recency_numbers
from src.models.cooccurrence_model import generate_cooccurrence_recommendation


def test_calculate_ensemble_scores_combines_all_three_models_with_default_weights(sample_draws_df):
    ensemble_df = calculate_ensemble_scores(sample_draws_df)

    assert list(ensemble_df.columns) == ["numero", "ensemble_score"]
    assert ensemble_df.shape == (38, 2)
    assert not ensemble_df["numero"].duplicated().any()

    # Corregido (v1.4.0): el default hardcodeado acá pasó de
    # {'frequency': 0.4, 'recency': 0.3, 'cooccurrence': 0.3} a
    # {'frequency': 0.4, 'recency': 0.4, 'cooccurrence': 0.2} -- el mismo que
    # config/system_config.yaml (fuente de verdad única, doctrina v1.1.0) --
    # así que estos valores dorados cambiaron respecto a versiones previas.
    top10 = list(ensemble_df.head(10)["numero"])
    assert top10 == [1, 2, 6, 3, 7, 4, 8, 5, 9, 25]
    assert ensemble_df.iloc[0]["ensemble_score"] == pytest.approx(12.0)

    numbers_seen = set(sample_draws_df[[f"n{i}" for i in range(1, 7)]].values.flatten())
    numbers_never_scored = numbers_seen - set(ensemble_df["numero"])
    assert numbers_never_scored == {39, 40}


def test_calculate_ensemble_scores_is_reproducible_across_repeated_calls(sample_draws_df):
    first = calculate_ensemble_scores(sample_draws_df)
    second = calculate_ensemble_scores(sample_draws_df)

    assert first.equals(second)


def test_calculate_ensemble_scores_breaks_exact_ties_by_ascending_numero(sample_draws_df):
    # Auditoría preventiva (FASE 0, v1.4.0): con los tres pesos en 0.0, todo
    # número que aparezca en algún top-list individual llega a
    # ensemble_score == 0.0 -- un empate garantizado y reproducible sin
    # depender de coincidencias del dataset real. Antes de este fix, el
    # desempate entre estos números dependía del orden de sort_values (quicksort
    # por default, no estable) combinado con el orden de inserción del dict de
    # scores -- ninguno de los dos es un criterio explícito, y sort_values sin
    # kind fijo no garantiza el mismo resultado entre versiones de pandas/numpy.
    # Ahora el desempate es explícito: numero ascendente.
    # n asimétricos elegidos para que el orden de inserción en el dict de scores
    # (frecuencia, luego recencia, luego co-ocurrencia -- el orden real de los
    # bucles en calculate_ensemble_scores) NO salga ascendente por casualidad:
    # freq=[1,2,3], recency=[6,7,8,9,15,10], cooccurrence=[1,2,3] ->
    # inserción [1,2,3,6,7,8,9,15,10] (15 antes que 10). Sin un criterio de
    # desempate explícito, este test fallaría si alguna vez se dejara de fijar.
    config = {
        "models": {
            "weights": {"frequency": 0.0, "recency": 0.0, "cooccurrence": 0.0},
            "parameters": {
                "frequency": {"n": 3},
                "recency": {"n": 6, "decay_factor": 0.9},
                "cooccurrence": {"n": 3, "min_support": 0.05},
            },
        }
    }

    ensemble_df = calculate_ensemble_scores(sample_draws_df, config)

    assert len(ensemble_df) > 1
    assert (ensemble_df["ensemble_score"] == 0.0).all()
    numeros = list(ensemble_df["numero"])
    assert numeros == sorted(numeros)


def test_calculate_ensemble_scores_respects_custom_weights_and_parameters(sample_draws_df):
    config = {
        "models": {
            "weights": {"frequency": 0.5, "recency": 0.0, "cooccurrence": 0.5},
            "parameters": {
                "frequency": {"n": 5},
                "recency": {"n": 5, "decay_factor": 0.9},
                "cooccurrence": {"n": 5, "min_support": 0.05},
            },
        }
    }

    ensemble_df = calculate_ensemble_scores(sample_draws_df, config)
    top5 = ensemble_df.head(5)

    assert list(top5["numero"]) == [1, 2, 3, 4, 5]
    assert list(top5["ensemble_score"]) == pytest.approx([20.0, 19.0, 18.0, 17.0, 16.0])


def test_calculate_ensemble_scores_treats_empty_config_dict_same_as_default(sample_draws_df):
    with_none = calculate_ensemble_scores(sample_draws_df, None)
    with_empty_dict = calculate_ensemble_scores(sample_draws_df, {})

    assert with_none.equals(with_empty_dict)


def test_get_ensemble_recommendation_returns_top_n_numbers_by_score(sample_draws_df):
    # Valores dorados actualizados en v1.4.0 junto con el default de weights
    # (ver test_calculate_ensemble_scores_combines_all_three_models_with_default_weights).
    assert get_ensemble_recommendation(sample_draws_df, n=6) == [1, 2, 6, 3, 7, 4]
    assert get_ensemble_recommendation(sample_draws_df, n=10) == [1, 2, 6, 3, 7, 4, 8, 5, 9, 25]


def test_get_ensemble_recommendation_with_custom_config_reflects_its_weights(sample_draws_df):
    config = {
        "models": {
            "weights": {"frequency": 0.5, "recency": 0.0, "cooccurrence": 0.5},
            "parameters": {
                "frequency": {"n": 5},
                "recency": {"n": 5, "decay_factor": 0.9},
                "cooccurrence": {"n": 5, "min_support": 0.05},
            },
        }
    }

    assert get_ensemble_recommendation(sample_draws_df, n=3, config=config) == [1, 2, 3]


def test_get_ensemble_recommendation_returns_all_scored_numbers_when_n_exceeds_them(
    sample_draws_df,
):
    result = get_ensemble_recommendation(sample_draws_df, n=50)

    assert len(result) == 38
    assert result[:10] == [1, 2, 6, 3, 7, 4, 8, 5, 9, 25]


def test_analyze_ensemble_composition_returns_expected_keys_and_default_weights(sample_draws_df):
    analysis = analyze_ensemble_composition(sample_draws_df)

    assert set(analysis.keys()) == {
        "ensemble_top",
        "model_contributions",
        "weights_used",
        "individual_models",
    }
    # weights_used y ensemble_top actualizados en v1.4.0: el default hardcodeado
    # en _resolve_ensemble_config pasó a coincidir con config/system_config.yaml
    # (fuente de verdad única, doctrina v1.1.0), de {0.4, 0.3, 0.3} a
    # {0.4, 0.4, 0.2}. model_contributions no cambia: es membership contra
    # individual_models (n=20 cada uno, sin relación con los pesos), no depende
    # de qué pesos se usaron para ordenar ensemble_top.
    assert analysis["weights_used"] == {"frequency": 0.4, "recency": 0.4, "cooccurrence": 0.2}
    assert analysis["ensemble_top"] == [1, 2, 6, 3, 7, 4, 8, 5, 9, 25]
    # Corregido (v1.3.0): individual_models ahora usa n=20 por modelo (el mismo
    # default que calculate_ensemble_scores, no el n=10 hardcodeado de antes), así
    # que más números del ensemble_top caen dentro de cada lista individual y las
    # contribuciones suben respecto al valor previo ({'frequency': 6,
    # 'cooccurrence': 9, 'recency': 4}).
    assert analysis["model_contributions"] == {"frequency": 6, "cooccurrence": 10, "recency": 5}
    assert set(analysis["individual_models"].keys()) == {"frequency", "recency", "cooccurrence"}
    assert len(analysis["individual_models"]["frequency"]) == 20


def test_analyze_ensemble_composition_individual_model_lists_respect_configured_n_parameters(
    sample_draws_df,
):
    config = {
        "models": {
            "weights": {"frequency": 1.0, "recency": 0.0, "cooccurrence": 0.0},
            "parameters": {
                "frequency": {"n": 3},
                "recency": {"n": 3, "decay_factor": 0.9},
                "cooccurrence": {"n": 3, "min_support": 0.05},
            },
        }
    }

    analysis = analyze_ensemble_composition(sample_draws_df, config)

    # Corregido (v1.3.0): analyze_ensemble_composition ignoraba los "parameters"
    # (n) del config al armar individual_models -- llamaba a
    # get_top_frequency_numbers, get_top_recency_numbers y
    # generate_cooccurrence_recommendation con n=10 hardcodeado, mientras que
    # ensemble_top sí usaba el n=3 configurado (vía get_ensemble_recommendation ->
    # calculate_ensemble_scores). Para una función cuyo propósito documentado es
    # "auditoría" de la composición del ensamble, individual_models ahora refleja
    # los mismos parámetros realmente usados para construir el ensamble auditado.
    assert len(analysis["individual_models"]["frequency"]) == 3
    assert len(analysis["individual_models"]["recency"]) == 3
    assert len(analysis["individual_models"]["cooccurrence"]) == 3
    assert analysis["ensemble_top"] == [1, 2, 3, 6, 7, 8]


def test_analyze_ensemble_composition_individual_model_lists_use_configured_decay_and_min_support(
    sample_draws_df,
):
    # decay_factor y min_support alejados de los defaults de calculate_ensemble_scores
    # (0.95 / 0.05): si analyze_ensemble_composition dejara de propagarlos y volviera
    # a esos defaults en silencio, individual_models divergiría de lo que
    # get_top_recency_numbers/generate_cooccurrence_recommendation producen con los
    # valores configurados, y esta comparación directa lo detectaría (a diferencia de
    # solo verificar longitudes, que no distingue qué decay_factor/min_support se usó).
    config = {
        "models": {
            "weights": {"frequency": 0.0, "recency": 1.0, "cooccurrence": 0.0},
            "parameters": {
                "frequency": {"n": 3},
                "recency": {"n": 3, "decay_factor": 0.5},
                "cooccurrence": {"n": 3, "min_support": 0.9},
            },
        }
    }

    analysis = analyze_ensemble_composition(sample_draws_df, config)

    assert analysis["individual_models"]["recency"] == get_top_recency_numbers(
        sample_draws_df, n=3, decay_factor=0.5
    )
    assert analysis["individual_models"]["cooccurrence"] == generate_cooccurrence_recommendation(
        sample_draws_df, n=3, min_support=0.9
    )
