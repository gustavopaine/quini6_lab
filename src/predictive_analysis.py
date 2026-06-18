import warnings
import pandas as pd

from src.data_loader import load_raw_data
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import DataConversionWarning

# ============================
# CONTROL FINO DE ADVERTENCIAS
# ============================
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")

warnings.filterwarnings("ignore", category=DataConversionWarning)


# ============================
# FEATURE ENGINEERING
# ============================
def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convierte sorteos históricos en vectores binarios (1–45)
    Representación de presencia/ausencia por sorteo
    """
    features = []

    for _, row in df.iterrows():
        vector = [0] * 45
        for n in row[["n1", "n2", "n3", "n4", "n5", "n6"]]:
            vector[n - 1] = 1
        features.append(vector)

    return pd.DataFrame(features, columns=[f"num_{i}" for i in range(1, 46)])


# ============================
# ENTRENAMIENTO
# ============================
def train_models(df: pd.DataFrame) -> dict:
    """
    Entrena un modelo independiente por posición (n1–n6)
    """
    X = prepare_features(df[:-1])
    y = df[["n1", "n2", "n3", "n4", "n5", "n6"]].iloc[1:]

    models = {}

    for col in y.columns:
        model = RandomForestClassifier(
            n_estimators=300,
            max_depth=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X, y[col])
        models[col] = model

    return models


# ============================
# PREDICCIÓN
# ============================
def predict_next_draw(models: dict, last_draw: pd.Series) -> dict:
    vector = [0] * 45
    for n in last_draw[["n1", "n2", "n3", "n4", "n5", "n6"]]:
        vector[n - 1] = 1

    prediction = {}
    for col, model in models.items():
        prediction[col] = int(model.predict([vector])[0])

    return prediction


# ============================
# MAIN
# ============================
def main():
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    print("✅ Datos cargados")

    models = train_models(df)
    print("✅ Modelos entrenados")

    last_draw = df.iloc[-1]
    prediction = predict_next_draw(models, last_draw)

    print("🎯 Predicción del próximo sorteo (ML):")
    print(prediction)


if __name__ == "__main__":
    main()
