import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def compute_frequencies(df: pd.DataFrame) -> pd.DataFrame:
    numbers = df[["n1", "n2", "n3", "n4", "n5", "n6"]].values.flatten()
    freq_df = pd.DataFrame(pd.Series(numbers).value_counts()).reset_index()
    freq_df.columns = ["numero", "frecuencia"]
    freq_df["frecuencia_relativa"] = freq_df["frecuencia"] / len(df)
    freq_df = freq_df.sort_values("frecuencia", ascending=False)
    return freq_df


def plot_frequencies(freq_df: pd.DataFrame) -> None:
    plt.figure(figsize=(12, 6))
    sns.barplot(
        x="numero", y="frecuencia", data=freq_df, palette="viridis", dodge=False
    )
    plt.title("Frecuencia absoluta de números")
    plt.show()

    plt.figure(figsize=(12, 6))
    sns.barplot(
        x="numero", y="frecuencia_relativa", data=freq_df, palette="magma", dodge=False
    )
    plt.title("Frecuencia relativa de números")
    plt.show()
