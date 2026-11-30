import pytest

from src.models.ensemble_model import (
    analyze_ensemble_composition,
    calculate_ensemble_scores,
    get_ensemble_recommendation,
)
from src.models.recency_model import get_top_recency_numbers
from src.models.cooccurrence_model import generate_cooccurrence_recommendation
from src.models.frequency_model import get_top_frequency_numbers


def _reference_ranking(df, weights=None, params=None):
    """Implementación de referencia, independiente de ensemble_model, de la regla
    documentada: cada modelo aporta weight * (20 - posición) a cada número de su
    lista; orden por puntaje descendente y número ascendente."""
    weights = weights or {"frequency": 0.4, "recency": 0.4, "cooccurrence": 0.2}
    params = params or {}
    lists = {
        "frequency": get_top_frequency_numbers(df, n=params.get("frequency", {}).get("n", 20)),
        "recency": get_top_recency_numbers(
            df,
            n=params.get("recency", {}).get("n", 20),
            decay_factor=params.get("recency", {}).get("decay_factor", 0.95),
        ),
        "cooccurrence": generate_cooccurrence_recommendation(
            df,
            n=params.get("cooccurrence", {}).get("n", 20),
            min_support=params.get("cooccurrence", {}).get("min_support", 0.05),
        ),
    }
    scores = {}
    for model, nums in lists.items():
        for i, num in enumerate(nums):
            scores[num] = scores.get(num, 0.0) + weights[model] * (20 - i)
    ranking = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranking, lists


def test_calculate_ensemble_scores_combines_all_three_models_with_default_weights(sample_draws_df):
    ensemble_df = calculate_ensemble_scores(sample_draws_df)
    ranking, lists = _reference_ranking(sample_draws_df)

    assert list(ensemble_df.columns) == ["numero", "ensemble_score"]
    assert not ensemble_df["numero"].duplicated().any()
    assert ensemble_df["numero"].tolist() == [n for n, _ in ranking]
    assert ensemble_df["ensemble_score"].tolist() == pytest.approx([sc for _, sc in ranking])
    assert set(ensemble_df["numero"]) == set().union(*map(set, lists.values()))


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
    ranking, _ = _reference_ranking(sample_draws_df)
    assert get_ensemble_recommendation(sample_draws_df, n=6) == [n for n, _ in ranking[:6]]
    assert get_ensemble_recommendation(sample_draws_df, n=10) == [n for n, _ in ranking[:10]]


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
    ranking, _ = _reference_ranking(sample_draws_df)
    result = get_ensemble_recommendation(sample_draws_df, n=50)
    assert result == [n for n, _ in ranking]
    assert len(result) < 46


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
    ranking, lists = _reference_ranking(sample_draws_df)
    top = [n for n, _ in ranking[:10]]
    assert analysis["ensemble_top"] == top
    expected_contrib = {m: sum(n in lists[m] for n in top) for m in lists}
    assert analysis["model_contributions"] == {m: c for m, c in expected_contrib.items() if c}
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
    ranking, _ = _reference_ranking(
        sample_draws_df, config["models"]["weights"], config["models"]["parameters"]
    )
    assert analysis["ensemble_top"] == [n for n, _ in ranking[:10]]
    assert analysis["ensemble_top"][:3] == [1, 2, 3]  # peso total en frecuencia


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
