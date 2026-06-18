"""
stability_monitor.py

Módulo avanzado para monitorear la estabilidad de patrones en el tiempo.
Detecta cambios estructurales, evalúa consistencia temporal y mide robustez.

Función doctrinaria:
- Evaluar la validez temporal de los patrones
- Detectar puntos de inflexión
- Proporcionar métricas de confianza para la toma de decisiones
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict
from src.models.ensemble_model import get_ensemble_recommendation


def calculate_windowed_ensembles(df: pd.DataFrame, window_sizes: list = None) -> dict:
    """
    Calcula ensambles para diferentes ventanas temporales.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos ordenados por fecha
        window_sizes (list): Lista de tamaños de ventana (en sorteos)
        
    Returns:
        dict: Ensamble para cada tamaño de ventana
    """
    if window_sizes is None:
        window_sizes = [30, 50, 100]
    
    df_sorted = df.sort_values('fecha').reset_index(drop=True)
    total_draws = len(df_sorted)
    windowed_ensembles = {}
    
    for window_size in window_sizes:
        if window_size >= total_draws:
            # Usar todo el dataset si la ventana es más grande
            window_df = df_sorted.copy()
        else:
            # Usar los últimos N sorteos
            window_df = df_sorted.tail(window_size).copy()
        
        try:
            ensemble = get_ensemble_recommendation(window_df, n=10)
            windowed_ensembles[window_size] = ensemble
        except Exception as e:
            print(f"⚠️  Error calculando ensamble para ventana {window_size}: {e}")
            windowed_ensembles[window_size] = []
    
    return windowed_ensembles


def calculate_stability_metrics(windowed_ensembles: dict, base_window: int = 30) -> dict:
    """
    Calcula métricas de estabilidad comparando ensambles de diferentes ventanas.
    
    Args:
        windowed_ensembles (dict): Ensamble para cada tamaño de ventana
        base_window (int): Tamaño de ventana base para comparaciones
        
    Returns:
        dict: Métricas de estabilidad
    """
    if base_window not in windowed_ensembles:
        base_window = min(windowed_ensembles.keys())
    
    base_ensemble = set(windowed_ensembles[base_window])
    stability_metrics = {
        'window_sensitivity': [],
        'persistence_mean': 0.0,
        'robustness': 0.0,
        'entropy': 0.0
    }
    
    # Calcular overlap con ventana base
    overlaps = []
    for window_size, ensemble in windowed_ensembles.items():
        if ensemble:
            overlap = len(base_ensemble & set(ensemble)) / len(base_ensemble)
            stability_metrics['window_sensitivity'].append({
                'window': window_size,
                'overlap_with_base': overlap
            })
            overlaps.append(overlap)
    
    # Calcular métricas agregadas
    if overlaps:
        stability_metrics['persistence_mean'] = np.mean(overlaps)
        stability_metrics['robustness'] = min(overlaps)  # Robustez mínima
    
    # Calcular entropía del ensamble base
    if base_ensemble:
        # Para simplicidad, usamos entropía de la distribución uniforme
        # En implementaciones futuras, podríamos usar scores reales
        stability_metrics['entropy'] = np.log(len(base_ensemble))
    
    return stability_metrics


def detect_structural_breaks(df: pd.DataFrame, sensitivity: float = 0.1) -> dict:
    """
    Detecta cambios estructurales en los patrones del sorteo.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        sensitivity (float): Sensibilidad a cambios (0.0-1.0)
        
    Returns:
        dict: Información sobre posibles puntos de inflexión
    """
    df_sorted = df.sort_values('fecha').reset_index(drop=True)
    total_draws = len(df_sorted)
    
    if total_draws < 20:
        return {'structural_break_detected': False, 'confidence': 0.0}
    
    # Dividir en dos mitades
    mid_point = total_draws // 2
    first_half = df_sorted.head(mid_point).copy()
    second_half = df_sorted.tail(total_draws - mid_point).copy()
    
    try:
        # Calcular ensambles para cada mitad
        ensemble_first = set(get_ensemble_recommendation(first_half, n=10))
        ensemble_second = set(get_ensemble_recommendation(second_half, n=10))
        
        # Calcular diferencia
        symmetric_diff = len(ensemble_first.symmetric_difference(ensemble_second))
        total_unique = len(ensemble_first | ensemble_second)
        
        if total_unique == 0:
            change_ratio = 0.0
        else:
            change_ratio = symmetric_diff / total_unique
        
        # Determinar si hay cambio estructural
        structural_break = change_ratio > sensitivity
        confidence = min(change_ratio / sensitivity, 1.0)
        
        return {
            'structural_break_detected': structural_break,
            'confidence': confidence,
            'change_ratio': change_ratio,
            'first_half_ensemble': list(ensemble_first),
            'second_half_ensemble': list(ensemble_second)
        }
        
    except Exception as e:
        print(f"⚠️  Error detectando cambios estructurales: {e}")
        return {'structural_break_detected': False, 'confidence': 0.0}


def evaluate_stability_status(stability_metrics: dict, config: dict = None) -> str:
    """
    Evalúa el estado de estabilidad basado en las métricas.
    
    Args:
        stability_metrics (dict): Métricas de estabilidad
        config (dict): Configuración del sistema
        
    Returns:
        str: Estado de estabilidad ('STABLE', 'VOLATILE', 'UNSTABLE')
    """
    if config is None:
        thresholds = {'stable': 0.7, 'volatile': 0.4}
    else:
        stability_config = config.get('analysis', {}).get('stability_monitor', {})
        thresholds = {
            'stable': stability_config.get('min_persistence', 0.7),
            'volatile': stability_config.get('min_persistence', 0.7) * 0.6
        }
    
    persistence = stability_metrics.get('persistence_mean', 0.0)
    
    if persistence >= thresholds['stable']:
        return 'STABLE'
    elif persistence >= thresholds['volatile']:
        return 'VOLATILE'
    else:
        return 'UNSTABLE'


def run_advanced_stability_analysis(df: pd.DataFrame, config: dict = None) -> dict:
    """
    Ejecuta análisis completo de estabilidad avanzada.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        config (dict): Configuración del sistema
        
    Returns:
        dict: Resultados completos del análisis de estabilidad
    """
    if config is None:
        window_sizes = [30, 50, 100]
        sensitivity = 0.1
    else:
        stability_config = config.get('analysis', {}).get('stability_monitor', {})
        window_sizes = stability_config.get('window_sizes', [30, 50, 100])
        sensitivity = config.get('analysis', {}).get('drift_detector', {}).get('sensitivity', 0.1)
    
    # Calcular ensambles por ventana
    windowed_ensembles = calculate_windowed_ensembles(df, window_sizes)
    
    # Calcular métricas de estabilidad
    stability_metrics = calculate_stability_metrics(windowed_ensembles)
    
    # Detectar cambios estructurales
    structural_analysis = detect_structural_breaks(df, sensitivity)
    
    # Evaluar estado de estabilidad
    stability_status = evaluate_stability_status(stability_metrics, config)
    
    return {
        'stability_metrics': stability_metrics,
        'windowed_ensembles': windowed_ensembles,
        'structural_analysis': structural_analysis,
        'stability_status': stability_status,
        'config_used': {
            'window_sizes': window_sizes,
            'sensitivity': sensitivity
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
    
    # Ejecutar análisis de estabilidad
    stability_results = run_advanced_stability_analysis(df, config)
    
    print("\n📊 ANÁLISIS DE ESTABILIDAD AVANZADO")
    print("=" * 50)
    
    # Mostrar métricas
    metrics = stability_results['stability_metrics']
    print(f"Estado de estabilidad: {stability_results['stability_status']}")
    print(f"Persistence mean: {metrics['persistence_mean']:.4f}")
    print(f"Robustness: {metrics['robustness']:.4f}")
    print(f"Entropy: {metrics['entropy']:.4f}")
    
    print(f"\n🔍 Sensibilidad por ventana:")
    for item in metrics['window_sensitivity']:
        print(f"  Ventana {item['window']:3d}: {item['overlap_with_base']:.4f}")
    
    # Mostrar análisis estructural
    structural = stability_results['structural_break_detected']
    print(f"\n🚨 Cambio estructural detectado: {structural['structural_break_detected']}")
    if structural['structural_break_detected']:
        print(f"   Confianza: {structural['confidence']:.4f}")
        print(f"   Ratio de cambio: {structural['change_ratio']:.4f}")