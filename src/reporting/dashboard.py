"""
dashboard.py

Dashboard interactivo para visualización del sistema de decisión bajo incertidumbre.
Genera gráficos estáticos profesionales en formato PNG.

Función doctrinaria:
- Visualizar estabilidad temporal
- Mostrar composición del ensamble
- Monitorear detección de deriva
- Presentar patrones por modalidad
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os
from datetime import datetime
from collections import Counter


class Quini6Dashboard:
    def __init__(self, output_dir="output/dashboards"):
        """
        Inicializa el dashboard.
        
        Args:
            output_dir (str): Directorio de salida para los gráficos
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Configuración de estilo
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
    def plot_ensemble_composition(self, ensemble_numbers, model_contributions=None, 
                                title="Composición del Ensamble Dinámico"):
        """
        Visualiza la composición del ensamble dinámico.
        """
        fig, ax = plt.subplots(1, 1, figsize=(12, 6))
        
        # Crear datos para el gráfico
        numbers = ensemble_numbers
        positions = range(1, len(numbers) + 1)
        
        # Colores según contribución de modelos
        if model_contributions:
            colors = []
            for num in numbers:
                if num in model_contributions.get('frequency', []):
                    colors.append('#FF6B6B')  # Rojo - Frecuencia
                elif num in model_contributions.get('recency', []):
                    colors.append('#4ECDC4')  # Verde - Recencia
                elif num in model_contributions.get('cooccurrence', []):
                    colors.append('#45B7D1')  # Azul - Co-ocurrencia
                else:
                    colors.append('#96CEB4')  # Verde claro - Otros
        else:
            colors = ['#FF6B6B'] * len(numbers)
        
        bars = ax.bar(positions, [1] * len(numbers), color=colors, alpha=0.8)
        
        # Añadir etiquetas con los números
        for i, (bar, num) in enumerate(zip(bars, numbers)):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()/2, 
                   str(num), ha='center', va='center', fontweight='bold', fontsize=14)
        
        ax.set_xlabel('Posición en el Ensamble')
        ax.set_ylabel('Puntuación Relativa')
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_xticks(positions)
        ax.set_ylim(0, 1.2)
        
        # Leyenda
        if model_contributions:
            legend_elements = [
                plt.Rectangle((0,0),1,1, facecolor='#FF6B6B', label='Frecuencia'),
                plt.Rectangle((0,0),1,1, facecolor='#4ECDC4', label='Recencia'),
                plt.Rectangle((0,0),1,1, facecolor='#45B7D1', label='Co-ocurrencia'),
                plt.Rectangle((0,0),1,1, facecolor='#96CEB4', label='Otros')
            ]
            ax.legend(handles=legend_elements, loc='upper right')
        
        plt.tight_layout()
        filename = f"{self.output_dir}/ensemble_composition_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filename
    
    def plot_stability_timeline(self, windowed_ensembles, title="Estabilidad Temporal del Ensamble"):
        """
        Visualiza la estabilidad del ensamble a través de diferentes ventanas temporales.
        """
        if not windowed_ensembles:
            return None
            
        windows = sorted(windowed_ensembles.keys())
        overlap_data = []
        
        # Calcular overlaps
        base_window = min(windows)
        base_ensemble = set(windowed_ensembles[base_window])
        
        for window in windows:
            if window in windowed_ensembles and windowed_ensembles[window]:
                overlap = len(base_ensemble & set(windowed_ensembles[window])) / len(base_ensemble)
                overlap_data.append(overlap)
            else:
                overlap_data.append(0)
        
        fig, ax = plt.subplots(1, 1, figsize=(12, 6))
        bars = ax.bar(windows, overlap_data, color='#45B7D1', alpha=0.8)
        
        # Añadir valores en las barras
        for bar, overlap in zip(bars, overlap_data):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                   f'{overlap:.2f}', ha='center', va='bottom', fontweight='bold')
        
        ax.set_xlabel('Tamaño de Ventana (Sorteos)')
        ax.set_ylabel('Overlap con Ventana Base')
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_ylim(0, 1.1)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        filename = f"{self.output_dir}/stability_timeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filename
    
    def plot_frequency_distribution(self, df, title="Distribución de Frecuencias - Tradicional"):
        """
        Visualiza la distribución de frecuencias de todos los números.
        """
        # Extraer todos los números
        all_numbers = []
        for _, row in df.iterrows():
            for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
                all_numbers.append(row[col])
        
        counter = Counter(all_numbers)
        freq_data = [counter.get(i, 0) for i in range(46)]  # 0-45
        
        fig, ax = plt.subplots(1, 1, figsize=(15, 6))
        bars = ax.bar(range(46), freq_data, color='#FF6B6B', alpha=0.8)
        
        # Resaltar top 6
        top_6 = sorted(counter.items(), key=lambda x: x[1], reverse=True)[:6]
        top_numbers = [num for num, _ in top_6]
        
        for i, bar in enumerate(bars):
            if i in top_numbers:
                bar.set_color('#4ECDC4')
                bar.set_alpha(1.0)
        
        ax.set_xlabel('Número')
        ax.set_ylabel('Frecuencia')
        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # Leyenda
        legend_elements = [
            plt.Rectangle((0,0),1,1, facecolor='#4ECDC4', label='Top 6 Más Frecuentes'),
            plt.Rectangle((0,0),1,1, facecolor='#FF6B6B', label='Otros Números')
        ]
        ax.legend(handles=legend_elements, loc='upper right')
        
        plt.tight_layout()
        filename = f"{self.output_dir}/frequency_distribution_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filename
    
    def plot_modalidad_comparison(self, diag_modalidad, title="Comparación de Patrones por Modalidad"):
        """
        Compara los top 6 de cada modalidad.
        """
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        axes = axes.flatten()
        
        modalidades = ["Tradicional", "La Segunda", "Revancha", "Siempre Sale"]
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']
        
        for idx, (mod_name, mod_key) in enumerate(zip(modalidades, 
                                                    ["Tradicional", "La Segunda", "Revancha", "Siempre Sale"])):
            if mod_key in diag_modalidad:
                top_numbers = diag_modalidad[mod_key].get('top', [])
                if top_numbers:
                    bars = axes[idx].bar(range(1, len(top_numbers) + 1), 
                                       [1] * len(top_numbers), 
                                       color=colors[idx], alpha=0.8)
                    
                    for i, (bar, num) in enumerate(zip(bars, top_numbers)):
                        axes[idx].text(bar.get_x() + bar.get_width()/2, bar.get_height()/2,
                                     str(num), ha='center', va='center', 
                                     fontweight='bold', fontsize=12)
                    
                    axes[idx].set_title(f'{mod_name}\nTop 6 Más Frecuentes', fontweight='bold')
                    axes[idx].set_xlabel('Posición')
                    axes[idx].set_ylabel('Puntuación')
                    axes[idx].set_xticks(range(1, len(top_numbers) + 1))
                    axes[idx].set_ylim(0, 1.2)
                else:
                    axes[idx].text(0.5, 0.5, 'Sin datos', ha='center', va='center', 
                                 transform=axes[idx].transAxes, fontweight='bold')
                    axes[idx].set_title(mod_name, fontweight='bold')
            else:
                axes[idx].text(0.5, 0.5, 'No disponible', ha='center', va='center',
                             transform=axes[idx].transAxes, fontweight='bold')
                axes[idx].set_title(mod_name, fontweight='bold')
        
        plt.suptitle(title, fontsize=18, fontweight='bold')
        plt.tight_layout()
        filename = f"{self.output_dir}/modalidad_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filename
    
    def generate_complete_dashboard(self, df_tradicional, ensemble_numbers, 
                                 diag_modalidad, stability_results=None, 
                                 drift_results=None):
        """
        Genera un dashboard completo con todos los gráficos.
        
        Args:
            df_tradicional: DataFrame con datos de Tradicional
            ensemble_numbers: Lista de números del ensamble
            diag_modalidad: Diagnóstico por modalidad
            stability_results: Resultados de estabilidad (opcional)
            drift_results: Resultados de deriva (opcional)
            
        Returns:
            dict: Rutas de los archivos generados
        """
        print("📊 Generando dashboard interactivo...")
        
        generated_files = {}
        
        # 1. Composición del ensamble
        try:
            ensemble_file = self.plot_ensemble_composition(ensemble_numbers)
            generated_files['ensemble'] = ensemble_file
            print(f"✅ Ensamble: {os.path.basename(ensemble_file)}")
        except Exception as e:
            print(f"⚠️  Error generando ensamble: {e}")
        
        # 2. Estabilidad temporal
        if stability_results and 'windowed_ensembles' in stability_results:
            try:
                stability_file = self.plot_stability_timeline(stability_results['windowed_ensembles'])
                if stability_file:
                    generated_files['stability'] = stability_file
                    print(f"✅ Estabilidad: {os.path.basename(stability_file)}")
            except Exception as e:
                print(f"⚠️  Error generando estabilidad: {e}")
        
        # 3. Distribución de frecuencias
        try:
            freq_file = self.plot_frequency_distribution(df_tradicional)
            generated_files['frequency'] = freq_file
            print(f"✅ Frecuencia: {os.path.basename(freq_file)}")
        except Exception as e:
            print(f"⚠️  Error generando frecuencia: {e}")
        
        # 4. Comparación por modalidad
        try:
            modalidad_file = self.plot_modalidad_comparison(diag_modalidad)
            generated_files['modalidad'] = modalidad_file
            print(f"✅ Modalidad: {os.path.basename(modalidad_file)}")
        except Exception as e:
            print(f"⚠️  Error generando comparación por modalidad: {e}")
        
        print(f"\n🎯 Dashboard completo generado en: {self.output_dir}")
        return generated_files


# --------------------------------------------------
# EJECUCIÓN DE PRUEBA (opcional)
# --------------------------------------------------

if __name__ == "__main__":
    from src.data_loader import load_raw_data
    from src.models.ensemble_model import get_ensemble_recommendation
    from src.analysis.stability_monitor import run_advanced_stability_analysis
    
    # Cargar datos
    df_tradicional = load_raw_data("data/raw/quini6_historico.csv", modalidad="tradicional")
    
    # Generar ensamble
    ensemble_numbers = get_ensemble_recommendation(df_tradicional, n=6)
    
    # Diagnóstico por modalidad (simulado)
    diag_modalidad = {
        "Tradicional": {"top": [14, 27, 25, 5, 34, 2]},
        "La Segunda": {"top": [8, 37, 44, 26, 16, 35]},
        "Revancha": {"top": [22, 15, 19, 2, 34, 11]},
        "Siempre Sale": {"top": [40, 34, 24, 1, 29, 41]}
    }
    
    # Análisis de estabilidad
    stability_results = run_advanced_stability_analysis(df_tradicional)
    
    # Generar dashboard
    dashboard = Quini6Dashboard()
    files = dashboard.generate_complete_dashboard(
        df_tradicional=df_tradicional,
        ensemble_numbers=ensemble_numbers,
        diag_modalidad=diag_modalidad,
        stability_results=stability_results
    )
    
    print("\n📁 Archivos generados:")
    for name, path in files.items():
        print(f"  {name}: {path}")