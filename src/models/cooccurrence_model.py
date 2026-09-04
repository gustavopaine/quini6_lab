"""
cooccurrence_model.py

Modelo predictivo basado en co-ocurrencia (números que suelen salir juntos).
NO predice el futuro.
Genera una señal de "asociaciones fuertes" entre números.

Función doctrinaria:
- Identificar patrones ocultos de co-ocurrencia
- Complementar modelos de frecuencia y recencia
- Evitar sesgos de análisis individual
"""

import pandas as pd
from itertools import combinations
from collections import defaultdict


def calculate_cooccurrence_matrix(df: pd.DataFrame, min_support: float = 0.05) -> dict:
    """
    Calcula la matriz de co-ocurrencia entre todos los pares de números.
    
    Args:
        df (pd.DataFrame): DataFrame con columnas ['n1', 'n2', ..., 'n6']
        min_support (float): Soporte mínimo para considerar una regla válida (0.0-1.0)
        
    Returns:
        dict: Diccionario con métricas de co-ocurrencia
    """
    # Contar apariciones individuales
    number_counts = defaultdict(int)
    pair_counts = defaultdict(int)
    total_draws = len(df)
    
    # Procesar cada sorteo
    for _, row in df.iterrows():
        numbers = [row[f'n{i+1}'] for i in range(6)]
        
        # Contar apariciones individuales
        for num in numbers:
            number_counts[num] += 1
        
        # Contar pares (combinaciones de 2)
        for pair in combinations(sorted(numbers), 2):
            pair_counts[pair] += 1
    
    # Calcular métricas para cada par
    cooccurrence_rules = []
    for pair, count in pair_counts.items():
        support = count / total_draws
        if support >= min_support:
            num1, num2 = pair
            confidence_1_to_2 = count / number_counts[num1] if number_counts[num1] > 0 else 0
            confidence_2_to_1 = count / number_counts[num2] if number_counts[num2] > 0 else 0
            lift = support / ((number_counts[num1]/total_draws) * (number_counts[num2]/total_draws)) if number_counts[num1] > 0 and number_counts[num2] > 0 else 0
            
            cooccurrence_rules.append({
                'pair': pair,
                'num1': num1,
                'num2': num2,
                'support': support,
                'confidence_1_to_2': confidence_1_to_2,
                'confidence_2_to_1': confidence_2_to_1,
                'lift': lift,
                'count': count
            })
    
    return {
        'rules': cooccurrence_rules,
        'total_draws': total_draws,
        'number_counts': dict(number_counts),
        'min_support': min_support
    }


def _backfill_with_frequent_numbers(result_numbers: list, number_counts: dict, n: int,
                                   exclude: int = None) -> list:
    """Completa result_numbers (in-place) con los números más frecuentes hasta llegar a n."""
    if len(result_numbers) >= n:
        return result_numbers
    frequent_numbers = sorted(number_counts.keys(), key=lambda x: number_counts[x], reverse=True)
    for num in frequent_numbers:
        if num not in result_numbers and num != exclude:
            result_numbers.append(num)
            if len(result_numbers) >= n:
                break
    return result_numbers


def get_top_cooccurring_numbers(df: pd.DataFrame, target_number: int = None,
                              n: int = 6, min_support: float = 0.05) -> list:
    """
    Obtiene los números que más co-ocurren con un número objetivo,
    o los números con mayor co-ocurrencia general si no se especifica objetivo.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        target_number (int): Número objetivo para encontrar asociaciones
        n (int): Número de resultados a devolver
        min_support (float): Soporte mínimo para considerar reglas
        
    Returns:
        list: Lista de números ordenados por co-ocurrencia
    """
    cooccurrence_data = calculate_cooccurrence_matrix(df, min_support)
    rules = cooccurrence_data['rules']
    
    if target_number is not None:
        # Encontrar números que co-ocurren con el objetivo
        associated_numbers = []
        for rule in rules:
            if rule['num1'] == target_number:
                associated_numbers.append((rule['num2'], rule['support']))
            elif rule['num2'] == target_number:
                associated_numbers.append((rule['num1'], rule['support']))
        
        # Ordenar por soporte descendente
        associated_numbers.sort(key=lambda x: x[1], reverse=True)
        result_numbers = [num for num, _ in associated_numbers[:n]]

        # Si no hay suficientes asociaciones, completar con números frecuentes
        result_numbers = _backfill_with_frequent_numbers(
            result_numbers, cooccurrence_data['number_counts'], n, exclude=target_number
        )
    else:
        # Obtener números con mayor co-ocurrencia general
        number_scores = defaultdict(float)
        for rule in rules:
            number_scores[rule['num1']] += rule['support']
            number_scores[rule['num2']] += rule['support']

        # Ordenar por score descendente
        sorted_numbers = sorted(number_scores.items(), key=lambda x: x[1], reverse=True)
        result_numbers = [num for num, _ in sorted_numbers[:n]]

        # Si min_support filtró todas las reglas (o no hay suficientes), completar
        # con los números más frecuentes -- mismo backfill que la rama con target.
        result_numbers = _backfill_with_frequent_numbers(
            result_numbers, cooccurrence_data['number_counts'], n
        )

    return result_numbers


def generate_cooccurrence_recommendation(df: pd.DataFrame, n: int = 6, 
                                       min_support: float = 0.05) -> list:
    """
    Genera una recomendación completa basada en co-ocurrencia.
    
    Estrategia:
    1. Seleccionar el número más frecuente como ancla
    2. Encontrar sus mejores asociaciones
    3. Completar con otros números de alta co-ocurrencia
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver
        min_support (float): Soporte mínimo para considerar reglas
        
    Returns:
        list: Lista de números recomendados
    """
    cooccurrence_data = calculate_cooccurrence_matrix(df, min_support)
    
    # Encontrar número más frecuente
    most_frequent = max(cooccurrence_data['number_counts'].items(), 
                       key=lambda x: x[1])[0]
    
    # Obtener sus asociaciones
    recommendations = get_top_cooccurring_numbers(
        df, target_number=most_frequent, n=n, min_support=min_support
    )
    
    # Asegurar que el número ancla esté incluido
    if most_frequent not in recommendations:
        recommendations = [most_frequent] + recommendations[:-1]
    
    return recommendations[:n]


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data
    
    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    
    # Calcular co-ocurrencia
    cooccurrence_data = calculate_cooccurrence_matrix(df, min_support=0.05)
    
    print(f"\n📊 ANÁLISIS DE CO-OCURRENCIA")
    print("=" * 60)
    print(f"Total sorteos analizados: {cooccurrence_data['total_draws']}")
    print(f"Reglas encontradas (soporte ≥ {cooccurrence_data['min_support']}): {len(cooccurrence_data['rules'])}")
    
    # Mostrar top 10 reglas
    print(f"\n🔝 TOP 10 REGLAS DE ASOCIACIÓN")
    print("-" * 50)
    sorted_rules = sorted(cooccurrence_data['rules'], 
                         key=lambda x: x['support'], reverse=True)
    
    for i, rule in enumerate(sorted_rules[:10]):
        print(f"{i+1:2d}. {rule['num1']:2d} ↔ {rule['num2']:2d} | "
              f"Soporte: {rule['support']:.3f} | "
              f"Confianza: {rule['confidence_1_to_2']:.3f}→{rule['confidence_2_to_1']:.3f} | "
              f"Lift: {rule['lift']:.3f}")
    
    # Generar recomendación
    recommendation = generate_cooccurrence_recommendation(df, n=6, min_support=0.05)
    print(f"\n🎯 Recomendación por co-ocurrencia: {recommendation}")