"""
run_check.py
Verificación integral del proyecto quini6_lab
"""

import sys
from pathlib import Path

# ─────────────────────────────────────────────
# 1. Ajuste de path del proyecto
# ─────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# ─────────────────────────────────────────────
# 2. Imports críticos
# ─────────────────────────────────────────────
# noqa: E402 -- deben ir después del sys.path.insert de arriba, que agrega
# PROJECT_ROOT al path antes de que estos imports puedan resolver "src.*"
from src.data_loader import load_raw_data  # noqa: E402
from src.predictive_analysis import train_models, predict_next_draw  # noqa: E402
from src.probabilistic_filter import compute_probabilistic_scores  # noqa: E402


# ─────────────────────────────────────────────
# 3. Ejecución de chequeos
# ─────────────────────────────────────────────
def main():

    print("🔍 Iniciando verificación integral del proyecto...\n")

    # ── Data loading
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    print(f"✅ Datos cargados correctamente ({len(df)} sorteos)")

    # ── Machine Learning
    models = train_models(df)
    last_draw = df.iloc[-1]
    ml_prediction = predict_next_draw(models, last_draw)
    print("✅ Módulo ML ejecutado correctamente")
    print("   Predicción ML:", ml_prediction)

    # ── Probabilistic filter
    prob_scores = compute_probabilistic_scores(df)
    print("✅ Filtro probabilístico ejecutado correctamente")
    print(prob_scores.head())

    print("\n🎯 Verificación COMPLETA. El sistema es funcional y coherente.")


# ─────────────────────────────────────────────
if __name__ == "__main__":
    main()
