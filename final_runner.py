"""
final_runner.py
Orquestador central del sistema de decisión bajo incertidumbre.
NO decide números.
COORDINA módulos para emitir una decisión racional, trazable y doctrinariamente sólida.
"""

import os
import pandas as pd
from collections import Counter
import yaml
from src.reporting.dashboard import Quini6Dashboard
from src.analysis.drift_detector import run_comprehensive_drift_analysis
from src.data_loader import load_raw_data
from src.predictive_analysis import train_models, predict_next_draw
from src.probabilistic_filter import compute_probabilistic_scores
from src.models.ensemble_model import (
    get_ensemble_recommendation,
    calculate_ensemble_scores,
)
from src.analysis.stability_monitor import run_advanced_stability_analysis
from src.decision_validity import evaluate_decision_validity
from src.exploration_policy import apply_exploration_policy
from src.decision_report import generate_decision_report
from src.decision_memory import DecisionMemory
from src.draw_checker import (
    compare_sets_with_draw,
    generate_detailed_audit_report,
    save_audit_to_file,
)


# ============================
# FUNCIONES AUXILIARES
# ============================


def load_system_config(config_path: str = "config/system_config.yaml") -> dict:
    """Carga la configuración del sistema desde archivo YAML."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def cargar_dataset_crudo(filepath: str) -> pd.DataFrame:
    """
    Carga el CSV tal como está, sin procesar modalidades.
    Solo limpia mínimamente las fechas.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")

    df = pd.read_csv(filepath)
    # Normalizar nombres de columna (como hace data_loader.py)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Filtrar filas con fecha válida
    df = df[df["fecha"].notna()]
    df = df[df["fecha"].str.match(r"\d{4}-\d{2}-\d{2}", na=False)]
    return df.reset_index(drop=True)


def parse_combinacion(celda):
    """Convierte '02-18-22...' en [2,18,22,...]"""
    if pd.isna(celda) or celda == "":
        return []
    nums_str = str(celda).replace(" ", "").split("-")
    try:
        return [int(x) for x in nums_str]
    except ValueError:
        return []


def diagnosticar_por_modalidad(df):
    """Analiza frecuencias por cada modalidad del sorteo."""
    COLUMNAS_MODALIDAD = ["tradicional", "la_segunda", "revancha", "siempre_sale"]
    resultado = {}

    for col in COLUMNAS_MODALIDAD:
        if col in df.columns:
            nombre_legible = col.replace("_", " ").title()
            numeros = []
            for valor in df[col].dropna():
                numeros.extend(parse_combinacion(valor))

            if numeros:
                counter = Counter(numeros)
                freq_df = pd.DataFrame(
                    counter.items(), columns=["numero", "frecuencia"]
                )
                freq_df = freq_df.sort_values(
                    "frecuencia", ascending=False
                ).reset_index(drop=True)
                # 👇 AHORA 6 NÚMEROS EN LUGAR DE 5
                top = freq_df.head(6)["numero"].tolist()
                bottom = freq_df.tail(6).sort_values("frecuencia")["numero"].tolist()
                resultado[nombre_legible] = {"top": top, "bottom": bottom}
            else:
                resultado[nombre_legible] = {"top": [], "bottom": []}

    return resultado


# ============================
# FINAL RUNNER
# ============================


def main():
    # --------------------------------------------------
    # 0. CARGAR CONFIGURACIÓN DEL SISTEMA
    # --------------------------------------------------
    config = load_system_config()
    print(f"\n⚙️  Sistema configurado en modo: {config['system']['mode']}")

    print("\n🚀 INICIANDO SISTEMA DE DECISIÓN BAJO INCERTIDUMBRE\n")

    # --------------------------------------------------
    # 1. DIAGNÓSTICO HISTÓRICO POR MODALIDAD
    # --------------------------------------------------
    df_crudo = cargar_dataset_crudo("data/raw/quini6_historico.csv")
    print(f"✅ Datos crudos cargados ({len(df_crudo)} sorteos)")

    print("\n📊 DIAGNÓSTICO HISTÓRICO POR MODALIDAD")
    diag_modalidad = diagnosticar_por_modalidad(df_crudo)

    for mod, stats in diag_modalidad.items():
        print(f"🔹 {mod}: Top={stats['top']}, Bottom={stats['bottom']}")

    # --------------------------------------------------
    # 2. CARGA PARA DECISIÓN (solo 'tradicional')
    # --------------------------------------------------
    df_tradicional = load_raw_data(
        "data/raw/quini6_historico.csv", modalidad="tradicional"
    )

    # --------------------------------------------------
    # 3. MODELOS PREDICTIVOS (SEÑAL ML) - Mantenido para compatibilidad
    # --------------------------------------------------
    models = train_models(df_tradicional)
    ml_prediction = predict_next_draw(models, df_tradicional.iloc[-1])
    print("\n🤖 Señal ML generada")

    # --------------------------------------------------
    # 4. FILTRO PROBABILÍSTICO - Mantenido para compatibilidad
    # --------------------------------------------------
    prob_df = compute_probabilistic_scores(df_tradicional)
    print("🎯 Filtro probabilístico aplicado")

    # --------------------------------------------------
    # 5. OPTIMIZADOR AGRESIVO PARA TRADICIONAL (5-6 ACIERTOS)
    # --------------------------------------------------
    print(
        "🔥 Generando combinación AGRESIVA para TRADICIONAL (objetivo: 5-6 aciertos)..."
    )

    try:
        from src.models.aggressive_tradicional_optimizer import (
            optimize_tradicional_aggressive,
            calculate_aggressive_confidence,
        )

        ensemble_numbers = optimize_tradicional_aggressive(df_tradicional, n=6)
        confidence = calculate_aggressive_confidence(df_tradicional, ensemble_numbers)

        ensemble_df = pd.DataFrame(
            {"numero": ensemble_numbers, "rank": range(1, len(ensemble_numbers) + 1)}
        )
        print(f"🎯 Combinación AGRESIVA TRADICIONAL: {ensemble_numbers}")
        print(f"📊 Confianza agresiva: {confidence:.3f}")

    except ImportError:
        # Fallback al optimizador cuántico
        print("⚠️  Optimizador agresivo no disponible. Usando optimizador cuántico...")
        from src.models.tradicional_optimizer import (
            optimize_tradicional_hybrid,
            calculate_tradicional_confidence_quantum,
        )

        ensemble_numbers = optimize_tradicional_hybrid(df_tradicional, n=6)
        confidence = calculate_tradicional_confidence_quantum(
            df_tradicional, ensemble_numbers
        )
        ensemble_df = pd.DataFrame(
            {"numero": ensemble_numbers, "rank": range(1, len(ensemble_numbers) + 1)}
        )
        print(f"✅ Combinación TRADICIONAL: {ensemble_numbers}")
        print(f"📊 Confianza cuántica: {confidence:.3f}")

    # --------------------------------------------------
    # 6. ANÁLISIS DE ESTABILIDAD AVANZADO (NUEVO)
    # --------------------------------------------------
    stability_results = run_advanced_stability_analysis(df_tradicional, config)
    stability_metrics = stability_results["stability_metrics"]
    print("📐 Estabilidad avanzada evaluada")

    # --------------------------------------------------
    # 6b. DETECCIÓN DE DERIVA CONCEPTUAL
    # --------------------------------------------------
    drift_results = run_comprehensive_drift_analysis(df_tradicional, config)
    print(f"🌊 Deriva conceptual detectada: {drift_results['overall_drift_detected']}")

    # --------------------------------------------------
    # 7. EVALUACIÓN DE VALIDEZ DEL CRITERIO
    # --------------------------------------------------
    decision_validity = evaluate_decision_validity(
        ensemble_df=ensemble_df,
        stability=stability_metrics,
        ml_prediction=ml_prediction,
    )
    print(f"🧠 Validez del criterio: {decision_validity['status']}")

    # --------------------------------------------------
    # 8. POLÍTICA DE EXPLORACIÓN / ACCIÓN
    # --------------------------------------------------
    exploration_result = apply_exploration_policy(
        ensemble_df=ensemble_df,
        decision_validity=decision_validity,
        confidence=confidence if "confidence" in locals() else None,
    )

    # --------------------------------------------------
    # 9. REGISTRO EN MEMORIA DOCTRINARIA
    # --------------------------------------------------
    decision_memory = DecisionMemory()
    decision_memory.record_decision(
        criterion_state=decision_validity["status"],
        policy=exploration_result["action"],
        exploration_numbers=exploration_result.get("selection"),
        stability_metrics=stability_metrics,
        ensemble_numbers=ensemble_numbers,
    )

    # --------------------------------------------------
    # 10. REPORTE FINAL
    # --------------------------------------------------
    report = generate_decision_report(
        ensemble_df=ensemble_df,
        decision_validity=decision_validity,
        exploration_result=exploration_result,
        stability_metrics=stability_metrics,
        dataset_diagnostics_by_modalidad=diag_modalidad,
    )

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)
    print("\n✅ EJECUCIÓN COMPLETA\n")

    # --------------------------------------------------
    # 11. CONTROL DE JUGADA CONTRA SORTEO REAL
    # --------------------------------------------------
    audit_config = config.get("reporting", {}).get("audit", {})
    save_audit = audit_config.get("save_to_file", True)

    print("\n🔎 ¿Quieres auditar todos los conjuntos generados contra un sorteo real?")
    print("Ingresa 's' para sí, cualquier otra tecla para omitir:")
    user_input = input().strip().lower()

    if user_input == "s":
        print("\n📅 Ingresa la fecha del sorteo (formato YYYY-MM-DD):")
        draw_date = input().strip()

        print("\n🔢 Ingresa los resultados reales del sorteo:")
        draw_results = {}
        modalidades = ["tradicional", "la segunda", "revancha", "siempre sale"]

        for mod in modalidades:
            print(f"{mod} (ej. 08-09-14-33-41-45):", end=" ")
            combinacion = input().strip()
            draw_results[mod] = parse_combinacion(combinacion)

        # Definir todos los conjuntos a comparar
        sets_to_check = {
            "resultado_ensamble": ensemble_numbers,
            "seleccion_final": exploration_result.get("selection", []),
            "top_tradicional": diag_modalidad.get("Tradicional", {}).get("top", []),
            "top_la_segunda": diag_modalidad.get("La Segunda", {}).get("top", []),
            "top_revancha": diag_modalidad.get("Revancha", {}).get("top", []),
            "top_siempre_sale": diag_modalidad.get("Siempre Sale", {}).get("top", []),
        }

        # Realizar comparación
        comparison = compare_sets_with_draw(sets_to_check, draw_results)
        report_audit = generate_detailed_audit_report(
            comparison, draw_date, draw_results
        )

        print("\n" + report_audit)

        # Guardar en archivo según configuración
        if save_audit:
            save_audit_to_file(report_audit, f"output/audit_quini6_{draw_date}.txt")

    # --------------------------------------------------
    # 12. GENERACIÓN DE DASHBOARD INTERACTIVO
    # --------------------------------------------------
    print("\n📊 ¿Quieres generar un dashboard interactivo?")
    print("Ingresa 's' para sí, cualquier otra tecla para omitir:")
    dashboard_input = input().strip().lower()

    if dashboard_input == "s":
        try:
            dashboard = Quini6Dashboard()
            dashboard_files = dashboard.generate_complete_dashboard(
                df_tradicional=df_tradicional,
                ensemble_numbers=ensemble_numbers,
                diag_modalidad=diag_modalidad,
                stability_results=stability_results,
            )
            print("✅ Dashboard generado exitosamente!")
        except Exception as e:
            print(f"⚠️  Error generando dashboard: {e}")


# ============================
# ENTRY POINT
# ============================

if __name__ == "__main__":
    main()
