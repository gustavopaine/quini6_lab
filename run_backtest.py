"""
run_backtest.py

Backtest walk-forward de todas las estrategias contra el azar, más el
diagnóstico estadístico del dataset. Guarda el reporte en un archivo.

Ejemplos:
    python run_backtest.py                              # Tradicional, todo el historial
    python run_backtest.py --ultimos 300                # solo los últimos 300 sorteos (rápido)
    python run_backtest.py --modalidad todas --ultimos 200
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time

from src.backtesting import default_strategies, format_comparison_report, run_full_comparison
from src.data_loader import DataValidationError, load_raw_data, validate_dataset
from src.rules import MODALITY_IDS
from src.statistical_diagnostics import build_diagnostics_report

logger = logging.getLogger("quini6_lab.backtest")


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Backtest walk-forward de estrategias Quini 6 contra el azar"
    )
    p.add_argument("--csv", default="data/raw/quini6_historico.csv", help="Ruta al CSV histórico")
    p.add_argument("--output", default="output/backtest_report.txt", help="Archivo de reporte")
    p.add_argument("--modalidad", default="tradicional", choices=[*MODALITY_IDS, "todas"])
    p.add_argument(
        "--min-history", type=int, default=30, help="Sorteos previos mínimos antes de evaluar"
    )
    p.add_argument(
        "--ultimos",
        type=int,
        default=None,
        help="Evaluar solo los últimos N sorteos (el historial previo se usa igual)",
    )
    p.add_argument("--seed", type=int, default=42, help="Semilla para estrategias aleatorias")
    p.add_argument(
        "--alpha", type=float, default=0.05, help="Nivel de significación (antes de corregir)"
    )
    return p.parse_args(argv)


def run_for_modality(args, modalidad: str) -> str:
    df = load_raw_data(args.csv, modalidad=modalidad)
    min_hist = args.min_history
    if args.ultimos:
        min_hist = max(args.min_history, len(df) - args.ultimos)
    if len(df) <= min_hist:
        raise ValueError(
            f"{modalidad}: hay {len(df)} sorteos; se necesitan más de {min_hist}. Bajá --min-history o --ultimos."
        )
    t0 = time.perf_counter()
    logger.info(
        "%s: evaluando %d sorteos (historial previo mínimo %d)...",
        modalidad,
        len(df) - min_hist,
        min_hist,
    )
    comparison = run_full_comparison(
        df, default_strategies(), min_history=min_hist, seed=args.seed, alpha=args.alpha
    )
    logger.info("%s: listo en %.1f s", modalidad, time.perf_counter() - t0)
    header = f"\n######## MODALIDAD: {modalidad.upper()} ({len(df)} sorteos) ########\n"
    return header + format_comparison_report(comparison) + "\n\n" + build_diagnostics_report(df)


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args(argv)

    try:
        quality = validate_dataset(args.csv)
    except FileNotFoundError:
        logger.error("No se encontró el archivo de datos: %s", args.csv)
        sys.exit(1)
    if not quality.es_valido:
        logger.warning("El dataset tiene errores de validación:\n%s", quality.resumen())

    mods = list(MODALITY_IDS) if args.modalidad == "todas" else [args.modalidad]
    parts = [
        "Parámetros: "
        f"csv={args.csv} modalidad={args.modalidad} min_history={args.min_history} "
        f"ultimos={args.ultimos} seed={args.seed} alpha={args.alpha}",
        "Calidad de datos:\n" + quality.resumen(),
    ]
    for m in mods:
        try:
            parts.append(run_for_modality(args, m))
        except (DataValidationError, ValueError) as e:
            logger.error("%s", e)
            parts.append(f"\n######## MODALIDAD: {m.upper()} ########\nNo evaluada: {e}\n")

    report = "\n".join(parts) + "\n"
    print(report)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info("Reporte guardado en %s", args.output)


if __name__ == "__main__":
    main()
