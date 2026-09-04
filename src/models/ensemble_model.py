"""
ensemble_model.py

Ensamble dinámico que combina múltiples modelos predictivos:
- Frecuencia
- Recencia  
- Co-ocurrencia

NO predice el futuro.
Combina señales de múltiples fuentes para generar una recomendación integrada.

Función doctrinaria:
- Integrar múltiples perspectivas analíticas
- Reducir sesgos de modelos individuales
- Generar recomendaciones más robustas
"""

import pandas as pd
from collections import defaultdict
from src.models.frequency_model import get_top_frequency_numbers
from src.models.recency_model import get_top_recency_numbers
from src.models.cooccurrence_model import generate_cooccurrence_recommendation


def _resolve_ensemble_config(config: dict = None) -> tuple:
    """
    Resuelve weights y model_params desde config, con los mismos defaults en
    todos los llamadores. calculate_ensemble_scores y analyze_ensemble_composition
    comparten este helper para no poder divergir en silencio (ver CHANGELOG v1.3.0:
    antes de compartirlo, un default cambiado en una función y no en la otra volvía
    a romper la fidelidad de la auditoría que ese fix arregló).

    default_weights refleja exactamente models.weights de config/system_config.yaml
    (fuente de verdad única, doctrina establecida en v1.1.0) y solo se usa cuando
    config es None o no trae la clave 'models.weights' -- p.ej. el fallback
    EMERGENCIA_SIN_CONFIG de final_runner.py cuando el YAML falta o está corrupto.
    Antes de la v1.4.0 este default estaba desincronizado del YAML real
    ({'frequency': 0.4, 'recency': 0.3, 'cooccurrence': 0.3} acá vs. {0.4, 0.4,
    0.2} en el YAML), así que el modo de emergencia degradaba a pesos distintos
    de los que el sistema usa en operación normal, sin que nada lo señalara.

    Returns:
        tuple: (weights: dict, model_params: dict)
    """
    default_weights = {'frequency': 0.4, 'recency': 0.4, 'cooccurrence': 0.2}
    if config is None:
        model_params = {
            'frequency': {'n': 20},
            'recency': {'n': 20, 'decay_factor': 0.95},
            'cooccurrence': {'n': 20, 'min_support': 0.05}
        }
        return default_weights, model_params

    weights = config.get('models', {}).get('weights', default_weights)
    model_params = config.get('models', {}).get('parameters', {})
    return weights, model_params


def calculate_ensemble_scores(df: pd.DataFrame, config: dict = None) -> pd.DataFrame:
    """
    Calcula puntuaciones combinadas usando un ensamble de modelos.

    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        config (dict): Configuración del sistema (opcional)

    Returns:
        pd.DataFrame: DataFrame con columnas ['numero', 'ensemble_score']
    """
    weights, model_params = _resolve_ensemble_config(config)

    # Obtener top números de cada modelo
    freq_top = get_top_frequency_numbers(
        df, 
        n=model_params.get('frequency', {}).get('n', 20)
    )
    
    recency_top = get_top_recency_numbers(
        df,
        n=model_params.get('recency', {}).get('n', 20),
        decay_factor=model_params.get('recency', {}).get('decay_factor', 0.95)
    )
    
    cooccur_top = generate_cooccurrence_recommendation(
        df,
        n=model_params.get('cooccurrence', {}).get('n', 20),
        min_support=model_params.get('cooccurrence', {}).get('min_support', 0.05)
    )
    
    # Calcular puntuaciones basadas en posición
    scores = defaultdict(float)
    max_position = 20
    
    # Puntuación por frecuencia (posición 1 = 20 puntos, posición 20 = 1 punto)
    for i, num in enumerate(freq_top):
        position_score = max_position - i
        scores[num] += weights['frequency'] * position_score
    
    # Puntuación por recencia
    for i, num in enumerate(recency_top):
        position_score = max_position - i
        scores[num] += weights['recency'] * position_score
    
    # Puntuación por co-ocurrencia
    for i, num in enumerate(cooccur_top):
        position_score = max_position - i
        scores[num] += weights['cooccurrence'] * position_score
    
    # Convertir a DataFrame
    ensemble_df = pd.DataFrame(list(scores.items()), columns=['numero', 'ensemble_score'])
    # Desempate explícito por numero ascendente: sort_values sin una clave
    # secundaria deja el orden entre empates librado a quicksort (no estable) y
    # al orden de inserción incidental del dict de scores -- ninguno de los dos
    # es una garantía entre versiones de pandas/numpy (auditoría preventiva,
    # CHANGELOG v1.4.0). Con la clave secundaria, el resultado es determinista
    # sin importar el algoritmo de sort.
    ensemble_df = ensemble_df.sort_values(
        ['ensemble_score', 'numero'], ascending=[False, True]
    ).reset_index(drop=True)

    return ensemble_df


def get_ensemble_recommendation(df: pd.DataFrame, n: int = 6, config: dict = None) -> list:
    """
    Obtiene la recomendación final del ensamble.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        n (int): Número de resultados a devolver
        config (dict): Configuración del sistema (opcional)
        
    Returns:
        list: Lista de números recomendados
    """
    ensemble_df = calculate_ensemble_scores(df, config)
    top_numbers = ensemble_df.head(n)['numero'].tolist()
    return top_numbers


def analyze_ensemble_composition(df: pd.DataFrame, config: dict = None) -> dict:
    """
    Analiza la composición del ensamble para auditoría.
    
    Args:
        df (pd.DataFrame): DataFrame con datos históricos
        config (dict): Configuración del sistema (opcional)

    Returns:
        dict: Análisis detallado de la composición del ensamble
    """
    weights, model_params = _resolve_ensemble_config(config)

    # Mismos parámetros que calculate_ensemble_scores usa para construir el
    # ensamble auditado -- si individual_models usara valores distintos (p.ej.
    # un n hardcodeado), la auditoría no reflejaría lo que realmente se combinó.
    freq_top = get_top_frequency_numbers(
        df, n=model_params.get('frequency', {}).get('n', 20)
    )
    recency_top = get_top_recency_numbers(
        df,
        n=model_params.get('recency', {}).get('n', 20),
        decay_factor=model_params.get('recency', {}).get('decay_factor', 0.95)
    )
    cooccur_top = generate_cooccurrence_recommendation(
        df,
        n=model_params.get('cooccurrence', {}).get('n', 20),
        min_support=model_params.get('cooccurrence', {}).get('min_support', 0.05)
    )

    ensemble_top = get_ensemble_recommendation(df, n=10, config=config)
    
    # Contar contribuciones
    contributions = defaultdict(int)
    for num in ensemble_top:
        if num in freq_top:
            contributions['frequency'] += 1
        if num in recency_top:
            contributions['recency'] += 1
        if num in cooccur_top:
            contributions['cooccurrence'] += 1
    
    return {
        'ensemble_top': ensemble_top,
        'model_contributions': dict(contributions),
        'weights_used': weights,
        'individual_models': {
            'frequency': freq_top,
            'recency': recency_top,
            'cooccurrence': cooccur_top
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
    
    # Calcular ensamble
    ensemble_df = calculate_ensemble_scores(df, config)
    
    print("\n📊 ENSAMBLE DINÁMICO")
    print("=" * 50)
    print("Top 10 números por puntuación combinada:")
    for idx, row in ensemble_df.head(10).iterrows():
        print(f"{idx+1:2d}. Número {int(row['numero']):2d} - Score: {row['ensemble_score']:.2f}")
    
    # Recomendación final
    recommendation = get_ensemble_recommendation(df, n=6, config=config)
    print(f"\n🎯 Recomendación final del ensamble: {recommendation}")
    
    # Análisis de composición
    analysis = analyze_ensemble_composition(df, config)
    print(f"\n🔍 Composición del ensamble:")
    print(f"  - Contribución frecuencia: {analysis['model_contributions'].get('frequency', 0)}/6")
    print(f"  - Contribución recencia: {analysis['model_contributions'].get('recency', 0)}/6")
    print(f"  - Contribución co-ocurrencia: {analysis['model_contributions'].get('cooccurrence', 0)}/6")