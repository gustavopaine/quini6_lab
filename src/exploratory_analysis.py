# Solo ejemplo de gráfico básico de dispersión
from src.data_loader import load_raw_data
import matplotlib.pyplot as plt


def main():
    df = load_raw_data("data/raw/quini6_historico_limpio.csv")
    plt.figure(figsize=(12, 6))
    plt.plot(df.index, df["n1"], label="n1")
    plt.plot(df.index, df["n2"], label="n2")
    plt.legend()
    plt.title("Exploratory Analysis - Primeros dos números")
    plt.show()


if __name__ == "__main__":
    main()
