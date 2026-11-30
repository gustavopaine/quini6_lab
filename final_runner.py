"""
final_runner.py

Orquestador del sistema de decisión bajo incertidumbre.

NO predice ni decide números por sí mismo: coordina módulos y emite una
decisión trazable (ACT / EXPLORE / ABSTAIN) basada en evidencia estadística.

Uso:
    python final_runner.py                    # interactivo (pregunta antes de actualizar/auditar/graficar)
    python final_runner.py --no-interactivo   # sin preguntas (CI, tareas programadas)
    python final_runner.py --no-interactivo --dashboard
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

import pandas as pd
import yaml

from src.analysis.drift_detector import run_comprehensive_drift_analysis
from src.analysis.stability_monitor import run_advanced_stability_analysis
from src.backtesting import evaluate_strategy_evidence, strategy_aggressive_optimizer
from src.data_loader import DataValidationError, load_raw_data, validate_dataset
from src.decision_memory import DecisionMemory
from src.decision_report import generate_decision_report
from src.decision_validity import calculate_stability_confidence, evaluate_decision_validity
from src.draw_checker import (
    compare_sets_with_draw,
    generate_detailed_audit_report,
    parse_combinacion,
    save_audit_to_file,
)
from src.exploration_policy import apply_exploration_policy
from src.logging_config import setup_logging
from src.rules import MODALITY_IDS
from src.statistical_diagnostics import chi_square_uniformity_test

logger = setup_logging()

# Configuración mínima de emergencia: solo evita el crash si el YAML falta.
DEFAULT_CONFIG = {"system": {"mode": "EMERGENCIA_SIN_CONFIG"}}
DEFAULT_CSV = "data/raw/quini6_historico.csv"


def load_system_config(config_path: str = "config/system_config.yaml") -> dict:
    """Carga el YAML; ante error informa y usa DEFAULT_CONFIG (no se cae)."""
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        if not isinstance(config, dict) or not config:
            raise ValueError("El archivo de configuración está vacío o mal formado")
        return config
    except FileNotFoundError:
        logger.warning("No se encontró '%s'. Usando configuración por defecto.", config_path)
        return DEFAULT_CONFIG
    except (yaml.YAMLError, ValueError) as e:
        logger.warning(
            "Error al parsear '%s' (%s). Usando configuración por defecto.", config_path, e
        )
        return DEFAULT_CONFIG


def cargar_dataset_crudo(filepath: str) -> pd.DataFrame:
    """CSV tal cual (sin validar), con columnas normalizadas. Se mantiene por compatibilidad."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")
    df = pd.read_csv(filepath, dtype=str)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df = df[df["fecha"].notna()]
    df = df[df["fecha"].str.match(r"\d{4}-\d{2}-\d{2}", na=False)]
    return df.reset_index(drop=True)


def diagnosticar_por_modalidad(csv_path: str) -> dict:
    """Top/bottom descriptivos y chi-cuadrado de uniformidad por modalidad, solo con datos validados.

    Una modalidad con datos inválidos se omite (y se informa) en lugar de
    calcular estadísticas sobre filas erróneas.
    """
    resultado = {}
    for mod in MODALITY_IDS:
        nombre = mod.replace("_", " ").title()
        try:
            df = load_raw_data(csv_path, modalidad=mod)
        except DataValidationError as e:
            logger.warning("Modalidad %s omitida del diagnóstico: %s", mod, e)
            resultado[nombre] = {"top": [], "bottom": [], "p_value": None, "n": 0, "error": str(e)}
            continue
        counter = Counter({n: 0 for n in range(46)})
        for col in ["n1", "n2", "n3", "n4", "n5", "n6"]:
            counter.update(df[col].tolist())
        ordered = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
        chi2 = chi_square_uniformity_test(df)
        resultado[nombre] = {
            "top": [n for n, _ in ordered[:6]],
            "bottom": [n for n, _ in sorted(counter.items(), key=lambda kv: (kv[1], kv[0]))[:6]],
            "p_value": chi2["p_value"],
            "n": len(df),
        }
    return resultado


def _ask(question: str, interactive: bool) -> bool:
    if not interactive:
        return False
    print(f"\n{question}\nIngresa 's' para sí, cualquier otra tecla para omitir:")
    try:
        return input().strip().lower() == "s"
    except EOFError:
        return False


def _maybe_update(csv_path: str, do_update: bool) -> None:
    if not do_update:
        return
    try:
        from src.data_updater import DataUpdateError, update_dataset
    except ImportError as e:
        print(
            f"⚠️  Faltan dependencias para actualizar datos ({e}). Se continúa con los datos existentes."
        )
        return
    try:
        result = update_dataset(csv_path=csv_path)
        if result["actualizado"]:
            print(
                f"✅ Se agregaron {result['sorteos_agregados']} sorteo(s). Backup: {result['backup_path']}"
            )
        else:
            print("ℹ️  El dataset ya estaba al día.")
    except DataUpdateError as e:
        logger.warning("No se pudo actualizar el dataset: %s", e)
        print(f"⚠️  No se pudo actualizar ({e}). Se continúa con los datos existentes.")
    except Exception as e:  # noqa: BLE001 - la actualización es opcional
        logger.warning("Error inesperado actualizando el dataset: %s", e, exc_info=True)
        print(f"⚠️  Error inesperado al actualizar ({e}). Se continúa con los datos existentes.")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Sistema de decisión bajo incertidumbre - Quini 6")
    p.add_argument("--csv", default=DEFAULT_CSV)
    p.add_argument("--config", default="config/system_config.yaml")
    p.add_argument(
        "--no-interactivo", action="store_true", help="No hacer preguntas (todas se responden 'no')"
    )
    p.add_argument(
        "--actualizar", action="store_true", help="Buscar sorteos nuevos antes de analizar"
    )
    p.add_argument("--dashboard", action="store_true", help="Generar los gráficos al final")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    interactive = not args.no_interactivo
    config = load_system_config(args.config)
    print(
        f"\n⚙️  Sistema configurado en modo: {config.get('system', {}).get('mode', 'desconocido')}"
    )
    print("\n🚀 INICIANDO SISTEMA DE DECISIÓN BAJO INCERTIDUMBRE\n")

    _maybe_update(
        args.csv,
        args.actualizar
        or _ask("🔄 ¿Buscar sorteos nuevos antes de analizar? (requiere internet)", interactive),
    )

    # 1. Calidad de datos (todas las modalidades)
    try:
        quality = validate_dataset(args.csv)
    except FileNotFoundError:
        print(f"❌ No se encontró el archivo de datos: {args.csv}")
        sys.exit(1)
    except DataValidationError as e:
        print(f"❌ El archivo {args.csv} no tiene el formato esperado ({e}).")
        sys.exit(1)
    print("🧾 CALIDAD DE DATOS")
    print(quality.resumen())

    try:
        df_tradicional = load_raw_data(args.csv, modalidad="tradicional")
    except DataValidationError as e:
        print(f"❌ Los datos de Tradicional no pasaron la validación: {e}")
        sys.exit(1)
    print(f"\n✅ Tradicional: {len(df_tradicional)} sorteos validados")

    print("\n📊 DIAGNÓSTICO HISTÓRICO POR MODALIDAD (descriptivo, no predictivo)")
    diag_modalidad = diagnosticar_por_modalidad(args.csv)
    for mod, st in diag_modalidad.items():
        p = f"{st['p_value']:.3f}" if st.get("p_value") is not None else "n/d"
        print(f"🔹 {mod}: más={st['top']} menos={st['bottom']} | uniformidad p={p}")

    try:
        from src.models.aggressive_tradicional_optimizer import optimize_tradicional_aggressive

        print(
            "\n🔥 Generando combinación con la heurística 'agresiva' (sin ventaja demostrada; ver backtest)..."
        )
        ensemble_numbers = optimize_tradicional_aggressive(df_tradicional, n=6)
        strategy_used = "aggressive_tradicional_optimizer"
        ensemble_df = pd.DataFrame(
            {"numero": ensemble_numbers, "rank": range(1, len(ensemble_numbers) + 1)}
        )
        print(f"🎯 Combinación candidata: {ensemble_numbers}")

        stability_results = run_advanced_stability_analysis(df_tradicional, config)
        stability_metrics = stability_results["stability_metrics"]
        print(
            f"📐 Estabilidad: {stability_results['stability_status']} (p={stability_metrics.get('persistence_p_value')})"
        )

        drift_results = run_comprehensive_drift_analysis(df_tradicional, config)
        print(f"🌊 Cambio de distribución detectado: {drift_results['overall_drift_detected']}")

        ev_cfg = config.get("analysis", {}).get("evidence", {})
        evidence = evaluate_strategy_evidence(
            df_tradicional,
            strategy_aggressive_optimizer,
            strategy_used,
            eval_draws=ev_cfg.get("eval_draws", 150),
            min_history=ev_cfg.get("min_history", 30),
            alpha=ev_cfg.get("alpha", 0.05),
        )
        print(
            f"🧪 Backtest de la estrategia emitida: p={evidence.get('p_value')} ({evidence.get('n_draws')} sorteos)"
        )

        alpha = config.get("decision", {}).get("alpha", 0.05)
        decision_validity = evaluate_decision_validity(
            stability_metrics, evidence=evidence, alpha=alpha
        )
        confidence = calculate_stability_confidence(stability_metrics, alpha=alpha)
        print(
            f"🧠 Validez del criterio: {decision_validity['status']} — {decision_validity['reason']}"
        )

        exploration_result = apply_exploration_policy(
            ensemble_df=ensemble_df, decision_validity=decision_validity, confidence=confidence
        )
        DecisionMemory().record_decision(
            criterion_state=decision_validity["status"],
            policy=exploration_result["action"],
            exploration_numbers=exploration_result.get("selection"),
            stability_metrics=stability_metrics,
            ensemble_numbers=ensemble_numbers,
        )
        report = generate_decision_report(
            ensemble_df=ensemble_df,
            decision_validity=decision_validity,
            exploration_result=exploration_result,
            stability_metrics=stability_metrics,
            dataset_diagnostics_by_modalidad=diag_modalidad,
            strategy_used=strategy_used,
            evidence=evidence,
        )
        print("\n" + "=" * 60 + "\n" + report + "\n" + "=" * 60)
        print("\n✅ EJECUCIÓN COMPLETA\n")
    except Exception as e:  # noqa: BLE001 - política FAILSAFE
        logger.error("Fallo inesperado en el pipeline de decisión: %s", e, exc_info=True)
        print(f"\n❌ Ocurrió un error inesperado durante el análisis: {e}")
        print(
            "🛡️  Política FAILSAFE aplicada: ABSTENCIÓN. No se emite ninguna selección de números."
        )
        print("    Revisá output/quini6_lab.log para el detalle técnico del error.")
        sys.exit(1)

    if _ask("🔎 ¿Quieres auditar los conjuntos generados contra un sorteo real?", interactive):
        _audit(ensemble_numbers, exploration_result, diag_modalidad, config)

    if args.dashboard or _ask("📊 ¿Quieres generar los gráficos (dashboard)?", interactive):
        try:
            from src.reporting.dashboard import Quini6Dashboard

            Quini6Dashboard().generate_complete_dashboard(
                df_tradicional=df_tradicional,
                ensemble_numbers=ensemble_numbers,
                diag_modalidad=diag_modalidad,
                stability_results=stability_results,
            )
            print("✅ Dashboard generado en output/dashboards/")
        except Exception as e:  # noqa: BLE001 - los gráficos son opcionales
            logger.warning("Error generando dashboard: %s", e, exc_info=True)
            print(f"⚠️  Error generando dashboard: {e}")


def _audit(ensemble_numbers, exploration_result, diag_modalidad, config):
    save_audit = config.get("reporting", {}).get("audit", {}).get("save_to_file", True)
    draw_date = input("\n📅 Fecha del sorteo (AAAA-MM-DD): ").strip()
    draw_results = {}
    for mod in ["tradicional", "la segunda", "revancha", "siempre sale"]:
        draw_results[mod] = parse_combinacion(input(f"{mod} (ej. 08-09-14-33-41-45): ").strip())
    sets_to_check = {
        "resultado_ensamble": ensemble_numbers,
        "seleccion_final": exploration_result.get("selection") or [],
        **{
            f"top_{k.lower().replace(' ', '_')}": v.get("top", [])
            for k, v in diag_modalidad.items()
        },
    }
    comparison = compare_sets_with_draw(sets_to_check, draw_results)
    report = generate_detailed_audit_report(comparison, draw_date, draw_results)
    print("\n" + report)
    if save_audit:
        save_audit_to_file(report, f"output/audit_quini6_{draw_date}.txt")


if __name__ == "__main__":
    main()
