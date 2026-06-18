import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def compute_parity(df: pd.DataFrame) -> pd.DataFrame:
    df_parity = df.copy()
    for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
        df_parity[col] = df_parity[col] % 2
    df_parity["even_count"] = df_parity[["n1", "n2", "n3", "n4", "n5", "n6"]].sum(
        axis=1
    )
    df_parity["odd_count"] = 6 - df_parity["even_count"]
    return df_parity[["fecha", "even_count", "odd_count"]]


def plot_parity(df_parity: pd.DataFrame) -> None:
    plt.figure(figsize=(12, 6))
    sns.histplot(
        df_parity["even_count"], bins=6, color="blue", label="Pares", kde=False
    )
    sns.histplot(
        df_parity["odd_count"], bins=6, color="red", label="Impares", kde=False
    )
    plt.legend()
    plt.title("Distribución de Pares e Impares por sorteo")
    plt.show()


def compute_sums(df: pd.DataFrame) -> pd.DataFrame:
    df_sum = df.copy()
    df_sum["sum_total"] = df_sum[["n1", "n2", "n3", "n4", "n5", "n6"]].sum(axis=1)
    return df_sum[["fecha", "sum_total"]]


def plot_sums(df_sum: pd.DataFrame) -> None:
    plt.figure(figsize=(12, 6))
    sns.histplot(df_sum["sum_total"], bins=20, color="green", kde=True)
    plt.title("Distribución de la suma total por sorteo")
    plt.show()
