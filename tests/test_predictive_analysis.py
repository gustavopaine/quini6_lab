import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from src.predictive_analysis import prepare_features, train_models, predict_next_draw


def test_prepare_features_returns_one_binary_column_per_number(sample_draws_df):
    features = prepare_features(sample_draws_df)
    assert features.shape == (len(sample_draws_df), 46)
    assert list(features.columns) == [f"num_{i:02d}" for i in range(46)]
    assert set(features.values.flatten()) <= {0, 1}


def test_prepare_features_marks_exactly_six_numbers_per_draw(sample_draws_df):
    features = prepare_features(sample_draws_df)
    assert (features.sum(axis=1) == 6).all()


def test_prepare_features_marks_correct_positions_for_a_known_draw():
    df = pd.DataFrame(
        [{"fecha": "2024-01-01", "n1": 0, "n2": 2, "n3": 3, "n4": 4, "n5": 5, "n6": 45}]
    )
    features = prepare_features(df)
    row = features.iloc[0]
    # Regresión v1.5.0: el 00 y el 45 ocupan posiciones distintas.
    assert row["num_00"] == 1
    assert row["num_45"] == 1
    assert row["num_02"] == 1
    assert row["num_01"] == 0
    assert row.sum() == 6


def test_prepare_features_handles_single_row_dataframe():
    df = pd.DataFrame(
        [{"fecha": "2024-01-01", "n1": 10, "n2": 11, "n3": 12, "n4": 13, "n5": 14, "n6": 15}]
    )
    features = prepare_features(df)
    assert features.shape == (1, 46)
    assert features.iloc[0].sum() == 6


def test_train_models_and_predict_next_draw_return_expected_structure(sample_draws_df):
    models = train_models(sample_draws_df)

    assert set(models.keys()) == {"n1", "n2", "n3", "n4", "n5", "n6"}
    for model in models.values():
        assert isinstance(model, RandomForestClassifier)
        assert model.n_estimators == 300

    last_draw = sample_draws_df.iloc[-1]
    prediction = predict_next_draw(models, last_draw)

    assert set(prediction.keys()) == set(models.keys())
    for value in prediction.values():
        assert isinstance(value, int)
        assert 0 <= value <= 45
