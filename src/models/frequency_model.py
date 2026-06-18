"""
frequency_model.py

Modelo predictivo basado en frecuencia (números que más han salido).
NO predice el futuro.
Genera una señal de "números calientes".

Función doctrinaria:
- Identificar patrones de frecuencia histórica
- Establecer baseline estadístico
- Complementar otros modelos
"""

import pandas as pd
from collections import Counter


def calculate_frequency_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula puntuaciones de frecuencia para cada número.
    
    Args:
        df (pd.DataFrame): DataFrame con columnas ['n1', 'n2', ..., 'n6']
        
    Returns:
        pd.DataFrame: DataFrame con columnas ['numero', 'frequency_score']
    """
    # Aplanar todos los números
    all_numbers = []
    for _, row in df.iterrows():
        for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
            all_numbers.append(row[col])
    
    # Contar frecuencias
    counter = Counter(all_numbers)
    
    # Convertir a DataFrame
    freq_df = pd.DataFrame(list(counter.items()), columns=['numero', 'frequency'])
    freq_df['frequency_score'] = freq_df['frequency'] / freq_df['frequency'].sum()
    freq_df = freq_df.sort_values('frequency_score', ascending=False).reset_index(drop=True)
    
    return freq_df[['numero', 'frequency_score']]


def get_top_frequency_numbers(df: pd.DataFrame, n: int = 6) -> list:
    """
    Obtiene los n números con mayor frecuencia.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver
        
    Returns:
        list: Lista de números ordenados por frecuencia
    """
    freq_df = calculate_frequency_scores(df)
    top_numbers = freq_df.head(n)['numero'].tolist()
    return top_numbers


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data
    
    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    
    # Calcular frecuencia
    freq_df = calculate_frequency_scores(df)
    
    print("\n📊 TOP 10 NÚMEROS POR FRECUENCIA")
    print("=" * 40)
    for idx, row in freq_df.head(10).iterrows():
        print(f"{idx+1:2d}. Número {int(row['numero']):2d} - Frecuencia: {row['frequency_score']:.4f}")
    
    print(f"\n🎯 Top 6 sugeridos por frecuencia: {get_top_frequency_numbers(df, n=6)}")