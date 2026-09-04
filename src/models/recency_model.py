"""
recency_model.py

Modelo predictivo basado en recencia (antigüedad de la última aparición).
NO predice el futuro.
Genera una señal de "números fríos" que podrían estar "calientes".

Función doctrinaria:
- Complementar el modelo de frecuencia
- Aportar perspectiva temporal
- Evitar sobreexplotación de números calientes
"""

import pandas as pd
import numpy as np
from datetime import datetime


def calculate_last_appearance(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula la última fecha en que apareció cada número.
    
    Args:
        df (pd.DataFrame): DataFrame con columnas ['fecha', 'n1', 'n2', ..., 'n6']
        
    Returns:
        pd.DataFrame: DataFrame con columnas ['numero', 'ultima_aparicion', 'dias_sin_salir']
    """
    # Obtener fecha más reciente del dataset
    latest_date = pd.to_datetime(df['fecha'].max())
    
    # Aplanar todos los números con sus fechas
    all_numbers = []
    for _, row in df.iterrows():
        fecha = pd.to_datetime(row['fecha'])
        for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
            numero = row[col]
            all_numbers.append({'numero': numero, 'fecha': fecha})
    
    # Crear DataFrame
    numbers_df = pd.DataFrame(all_numbers)
    
    # Encontrar última aparición de cada número
    last_appearance = numbers_df.groupby('numero')['fecha'].max().reset_index()
    last_appearance.columns = ['numero', 'ultima_aparicion']
    
    # Calcular días sin salir
    last_appearance['dias_sin_salir'] = (latest_date - last_appearance['ultima_aparicion']).dt.days
    
    return last_appearance


def calculate_recency_scores(df: pd.DataFrame, decay_factor: float = 0.95) -> pd.DataFrame:
    """
    Calcula puntuaciones de recencia para cada número.
    
    La puntuación se basa en:
    - Días sin salir (más días = mayor puntuación)
    - Factor de decaimiento exponencial para suavizar extremos
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        decay_factor (float): Factor de decaimiento (0.0-1.0).
                             Valores más altos dan más peso a números muy antiguos.
                             En el límite decay_factor=1.0 (sin decaimiento), se usa
                             dias_sin_salir directamente como score crudo: la fórmula
                             exponencial degenera a 0 para todos los números en ese
                             límite (1.0 ** dias_sin_salir == 1 siempre), perdiendo
                             toda la señal de recencia (ver CHANGELOG v1.3.0).

    Returns:
        pd.DataFrame: DataFrame con columnas ['numero', 'recency_score', 'dias_sin_salir']
    """
    # Calcular última aparición
    last_appearance = calculate_last_appearance(df)

    if decay_factor >= 1.0:
        # Sin decaimiento: la señal cruda es directamente los días sin salir.
        last_appearance['recency_score'] = last_appearance['dias_sin_salir'].astype(float)
    else:
        # Aplicar función de decaimiento exponencial
        # score = 1 - (decay_factor ^ dias_sin_salir)
        last_appearance['recency_score'] = 1 - np.power(decay_factor, last_appearance['dias_sin_salir'])
    
    # Normalizar scores a rango 0-1
    max_score = last_appearance['recency_score'].max()
    if max_score > 0:
        last_appearance['recency_score'] = last_appearance['recency_score'] / max_score
    
    # Ordenar por score descendente
    result = last_appearance[['numero', 'recency_score', 'dias_sin_salir']].sort_values(
        'recency_score', ascending=False
    ).reset_index(drop=True)
    
    return result


def get_top_recency_numbers(df: pd.DataFrame, n: int = 6, decay_factor: float = 0.95) -> list:
    """
    Obtiene los n números con mayor puntuación de recencia.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver
        decay_factor (float): Factor de decaimiento
        
    Returns:
        list: Lista de números ordenados por recencia
    """
    recency_df = calculate_recency_scores(df, decay_factor)
    top_numbers = recency_df.head(n)['numero'].tolist()
    return top_numbers


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data
    
    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    
    # Calcular recencia
    recency_scores = calculate_recency_scores(df, decay_factor=0.95)
    
    print("\n📊 TOP 10 NÚMEROS POR RECENCIA (MÁS FRÍOS)")
    print("=" * 50)
    for idx, row in recency_scores.head(10).iterrows():
        print(f"{idx+1:2d}. Número {int(row['numero']):2d} - Score: {row['recency_score']:.4f} "
              f"- Días sin salir: {int(row['dias_sin_salir'])}")
    
    print(f"\n🎯 Top 6 sugeridos por recencia: {get_top_recency_numbers(df, n=6)}")