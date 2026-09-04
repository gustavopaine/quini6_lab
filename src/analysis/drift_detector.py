"""
drift_detector.py

Detector de deriva conceptual en patrones del QUINI 6.
Identifica cambios estructurales en la distribución de números.

Función doctrinaria:
- Detectar puntos de inflexión en el comportamiento del sorteo
- Alertar sobre cambios en la estabilidad de patrones
- Proporcionar métricas para ajuste adaptativo
"""

import pandas as pd
import numpy as np
from datetime import datetime
from collections import Counter
from scipy import stats


def calculate_distribution_stats(df: pd.DataFrame) -> dict:
    """
    Calcula estadísticas de distribución para un conjunto de datos.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        
    Returns:
        dict: Estadísticas de distribución
    """
    all_numbers = []
    for _, row in df.iterrows():
        for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
            all_numbers.append(row[col])
    
    counter = Counter(all_numbers)
    total_draws = len(df)
    
    # Distribución de frecuencias
    freq_dist = [counter.get(i, 0) for i in range(46)]  # 0-45
    
    # Estadísticas
    mean_freq = np.mean(freq_dist)
    std_freq = np.std(freq_dist)
    skewness = stats.skew(freq_dist)
    kurtosis = stats.kurtosis(freq_dist)
    
    return {
        'frequency_distribution': freq_dist,
        'mean_frequency': mean_freq,
        'std_frequency': std_freq,
        'skewness': skewness,
        'kurtosis': kurtosis,
        'total_draws': total_draws,
        'unique_numbers': len([f for f in freq_dist if f > 0])
    }


def _total_variation_distance(freq_dist_a: list, freq_dist_b: list) -> float:
    """
    Distancia de variación total entre dos distribuciones de frecuencia por
    número (listas de 46 conteos). 0.0 = distribuciones idénticas, 1.0 =
    soportes completamente disjuntos (ningún número en común entre periodos).
    """
    total_a = sum(freq_dist_a)
    total_b = sum(freq_dist_b)
    if total_a == 0 or total_b == 0:
        return 0.0
    probs_a = [c / total_a for c in freq_dist_a]
    probs_b = [c / total_b for c in freq_dist_b]
    return 0.5 * sum(abs(a - b) for a, b in zip(probs_a, probs_b))


def detect_drift_between_periods(df: pd.DataFrame, split_ratio: float = 0.5,
                               sensitivity: float = 0.1) -> dict:
    """
    Detecta deriva entre dos periodos temporales.

    Combina dos señales complementarias: la forma agregada del histograma de
    frecuencias (media/std/skew/kurtosis) y el desplazamiento a nivel de
    número individual (number_level_shift, distancia de variación total). La
    primera sola no detecta un desplazamiento completo de qué números están
    calientes cuando el histograma conserva la misma forma (ver CHANGELOG
    v1.3.0); la segunda sí, porque compara directamente qué números
    concentran la frecuencia en cada periodo.

    Args:
        df (pd.DataFrame): DataFrame ordenado por fecha
        split_ratio (float): Proporción para dividir el dataset (0.0-1.0)
        sensitivity (float): Sensibilidad a cambios (0.0-1.0)

    Returns:
        dict: Resultados de detección de deriva
    """
    df_sorted = df.sort_values('fecha').reset_index(drop=True)
    total_draws = len(df_sorted)
    
    if total_draws < 20:
        return {'drift_detected': False, 'confidence': 0.0, 'metrics': {}}
    
    # Dividir en dos periodos
    split_point = int(total_draws * split_ratio)
    first_period = df_sorted.head(split_point).copy()
    second_period = df_sorted.tail(total_draws - split_point).copy()
    
    # Calcular estadísticas para cada periodo
    stats_first = calculate_distribution_stats(first_period)
    stats_second = calculate_distribution_stats(second_period)
    
    # Calcular diferencias normalizadas
    diff_mean = abs(stats_first['mean_frequency'] - stats_second['mean_frequency'])
    diff_std = abs(stats_first['std_frequency'] - stats_second['std_frequency'])
    diff_skew = abs(stats_first['skewness'] - stats_second['skewness'])
    diff_kurt = abs(stats_first['kurtosis'] - stats_second['kurtosis'])
    
    # Normalizar diferencias
    max_possible_diff = max(
        stats_first['mean_frequency'], 
        stats_second['mean_frequency']
    ) if max(stats_first['mean_frequency'], stats_second['mean_frequency']) > 0 else 1
    
    normalized_diff = (diff_mean + diff_std + diff_skew + diff_kurt) / (4 * max_possible_diff)

    # Desplazamiento a nivel de número individual, independiente de la forma agregada
    number_level_shift = _total_variation_distance(
        stats_first['frequency_distribution'], stats_second['frequency_distribution']
    )

    # Determinar si hay deriva: cualquiera de las dos señales alcanza la sensibilidad.
    # confidence toma la señal más fuerte de las dos, recortada a 1.0.
    drift_detected = normalized_diff > sensitivity or number_level_shift > sensitivity
    confidence = min(max(normalized_diff, number_level_shift) / sensitivity, 1.0)

    return {
        'drift_detected': drift_detected,
        'confidence': confidence,
        'normalized_difference': normalized_diff,
        'number_level_shift': number_level_shift,
        'metrics': {
            'first_period': {
                'draws': len(first_period),
                'mean_freq': stats_first['mean_frequency'],
                'std_freq': stats_first['std_frequency'],
                'skewness': stats_first['skewness'],
                'kurtosis': stats_first['kurtosis']
            },
            'second_period': {
                'draws': len(second_period),
                'mean_freq': stats_second['mean_frequency'],
                'std_freq': stats_second['std_frequency'],
                'skewness': stats_second['skewness'],
                'kurtosis': stats_second['kurtosis']
            }
        }
    }


def detect_recent_drift(df: pd.DataFrame, recent_window: int = 30, 
                       historical_window: int = 100, sensitivity: float = 0.1) -> dict:
    """
    Detecta deriva entre periodo reciente y periodo histórico.
    
    Args:
        df (pd.DataFrame): DataFrame ordenado por fecha
        recent_window (int): Tamaño de la ventana reciente
        historical_window (int): Tamaño de la ventana histórica
        sensitivity (float): Sensibilidad a cambios
        
    Returns:
        dict: Resultados de detección de deriva reciente
    """
    df_sorted = df.sort_values('fecha').reset_index(drop=True)
    total_draws = len(df_sorted)
    
    if total_draws < max(recent_window, historical_window):
        # Usar todo el dataset disponible
        recent_data = df_sorted.copy()
        historical_data = df_sorted.copy()
    else:
        recent_data = df_sorted.tail(recent_window).copy()
        historical_data = df_sorted.tail(historical_window).copy()
    
    # Calcular estadísticas
    stats_recent = calculate_distribution_stats(recent_data)
    stats_historical = calculate_distribution_stats(historical_data)
    
    # Calcular diferencias
    diff_mean = abs(stats_recent['mean_frequency'] - stats_historical['mean_frequency'])
    diff_std = abs(stats_recent['std_frequency'] - stats_historical['std_frequency'])
    
    # Normalizar
    base_std = max(stats_historical['std_frequency'], 0.1)  # Evitar división por cero
    normalized_diff = (diff_mean + diff_std) / (2 * base_std)
    
    drift_detected = normalized_diff > sensitivity
    confidence = min(normalized_diff / sensitivity, 1.0)
    
    return {
        'recent_drift_detected': drift_detected,
        'confidence': confidence,
        'normalized_difference': normalized_diff,
        'recent_window': recent_window,
        'historical_window': historical_window,
        'metrics': {
            'recent': {
                'draws': len(recent_data),
                'mean_freq': stats_recent['mean_frequency'],
                'std_freq': stats_recent['std_frequency']
            },
            'historical': {
                'draws': len(historical_data),
                'mean_freq': stats_historical['mean_frequency'],
                'std_freq': stats_historical['std_frequency']
            }
        }
    }


def run_comprehensive_drift_analysis(df: pd.DataFrame, config: dict = None) -> dict:
    """
    Ejecuta análisis completo de detección de deriva.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        config (dict): Configuración del sistema
        
    Returns:
        dict: Resultados completos del análisis de deriva
    """
    if config is None:
        sensitivity = 0.1
        recent_window = 30
        historical_window = 100
    else:
        analysis_config = config.get('analysis', {})
        drift_config = analysis_config.get('drift_detector', {})
        sensitivity = drift_config.get('sensitivity', 0.1)
        recent_window = drift_config.get('recent_window', 30)
        historical_window = drift_config.get('historical_window', 100)
    
    # Detección de deriva entre periodos
    period_drift = detect_drift_between_periods(df, sensitivity=sensitivity)
    
    # Detección de deriva reciente
    recent_drift = detect_recent_drift(
        df, 
        recent_window=recent_window, 
        historical_window=historical_window, 
        sensitivity=sensitivity
    )
    
    # Evaluación general
    any_drift_detected = period_drift['drift_detected'] or recent_drift['recent_drift_detected']
    max_confidence = max(period_drift['confidence'], recent_drift['confidence'])
    
    return {
        'period_drift': period_drift,
        'recent_drift': recent_drift,
        'overall_drift_detected': any_drift_detected,
        'max_confidence': max_confidence,
        'config_used': {
            'sensitivity': sensitivity,
            'recent_window': recent_window,
            'historical_window': historical_window
        }
    }


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data
    import yaml
    
    # Cargar datos
    df = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    
    # Cargar configuración
    try:
        with open("config/system_config.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        config = None
        print("⚠️  Archivo de configuración no encontrado. Usando valores por defecto.")
    
    # Ejecutar análisis de deriva
    drift_results = run_comprehensive_drift_analysis(df, config)
    
    print("\n📊 ANÁLISIS DE DERIVA CONCEPTUAL")
    print("=" * 50)
    
    print(f"Deriva general detectada: {drift_results['overall_drift_detected']}")
    print(f"Confianza máxima: {drift_results['max_confidence']:.4f}")
    
    print(f"\n🔍 Deriva entre periodos:")
    print(f"  Detectada: {drift_results['period_drift']['drift_detected']}")
    print(f"  Confianza: {drift_results['period_drift']['confidence']:.4f}")
    
    print(f"\n📈 Deriva reciente:")
    print(f"  Detectada: {drift_results['recent_drift']['recent_drift_detected']}")
    print(f"  Confianza: {drift_results['recent_drift']['confidence']:.4f}")
    print(f"  Ventana reciente: {drift_results['recent_drift']['recent_window']} sorteos")