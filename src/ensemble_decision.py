import pandas as pd
from src.data_loader import load_raw_data
from src.predictive_analysis import train_models, predict_next_draw
from src.probabilistic_filter import (
    global_frequencies,
    window_frequencies,
    probabilistic_score,
)

# ============================
# CONFIGURACIÓN
# ============================
TOTAL_NUMBERS = 45
DRAW_COLUMNS = ["n1", "n2", "n3", "n4", "n5", "n6"]

WEIGHT_PROB = 0.6  # peso del filtro probabilístico
WEIGHT_ML = 0.4  # peso del ML


# ============================
# ENSAMBLE DE DECISIÓN
# ============================
def ensemble_decision(
    prob_df: pd.DataFrame, ml_prediction: dict, top_k: int = 6
) -> pd.DataFrame:
    """
    Combina score probabilístico + señal ML
    """

    # Inicializar tabla base
    ensemble = prob_df[["numero", "score"]].copy()
    ensemble.rename(columns={"score": "prob_score"}, inplace=True)

    # Señal ML binaria
    ensemble["ml_signal"] = ensemble["numero"].apply(
        lambda x: 1 if x in ml_prediction.values() else 0
    )

    # Score combinado
    ensemble["ensemble_score"] = (
        WEIGHT_PROB * ensemble["prob_score"] + WEIGHT_ML * ensemble["ml_signal"]
    )

    ensemble = ensemble.sort_values("ensemble_score", ascending=False)

    return ensemble.head(top_k)


# ============================
# MAIN
# ============================
def main():
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")

    print("✅ Datos cargados")

    # --- Probabilidades ---
    global_df = global_frequencies(df)
    window_df = window_frequencies(df, window=50)

    prob_df = probabilistic_score(global_df, window_df, alpha=0.65)

    # --- ML ---
    models = train_models(df)
    last_draw = df.iloc[-1]

    ml_prediction = predict_next_draw(models, last_draw)

    print("\n🤖 Predicción ML:")
    print(ml_prediction)

    # --- Ensemble ---
    final_selection = ensemble_decision(prob_df, ml_prediction, top_k=6)

    print("\n🎯 Selección final por ENSAMBLE:")
    print(final_selection)


if __name__ == "__main__":
    main()
