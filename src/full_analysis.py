from src.data_loader import load_raw_data
from src.derived_metrics import compute_frequencies, plot_frequencies
from src.metrics_analysis import compute_parity, compute_sums, plot_parity, plot_sums
import pandas as pd


def main():
    df = load_raw_data("data/raw/quini6_historico_limpio.csv", modalidad="tradicional")
    print("✅ Datos cargados y normalizados")

    freq_df = compute_frequencies(df)
    print("\nFrecuencia absoluta y relativa de números:")
    print(freq_df.head())
    plot_frequencies(freq_df)

    df_parity = compute_parity(df)
    df_sum = compute_sums(df)

    df_metrics = df.merge(df_parity, on="fecha").merge(df_sum, on="fecha")
    df_metrics.to_csv("data/processed/metrics.csv", index=False)
    print("✅ Métricas derivadas exportadas a data/processed/metrics.csv")

    plot_parity(df_parity)
    plot_sums(df_sum)


if __name__ == "__main__":
    main()
