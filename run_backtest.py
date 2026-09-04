"""
run_backtest.py

Ejecuta el backtest walk-forward de todas las estrategias disponibles
y el diagnóstico estadístico riguroso del dataset. Guarda el reporte
en output/backtest_report.txt además de imprimirlo en consola.

Uso:
    python run_backtest.py [--min-history N]
"""

import argparse
import logging
import os
import sys

from src.data_loader import load_raw_data, DataValidationError
from src.backtesting import (
    run_full_comparison,
    format_comparison_report,
    default_strategies,
)
from src.statistical_diagnostics import build_diagnostics_report

logger = logging.getLogger("quini6_lab.backtest")


def parse_args():
    parser = argparse.ArgumentParser(description="Backtest walk-forward de estrategias Quini 6")
    parser.add_argument(
        "--min-history",
        type=int,
        default=30,
        help="Cantidad mínima de sorteos previos antes de empezar a evaluar (default: 30)",
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="data/raw/quini6_historico.csv",
        help="Ruta al CSV histórico",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output/backtest_report.txt",
        help="Archivo donde guardar el reporte",
    )
    return parser.parse_args()


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()

    try:
        df = load_raw_data(args.csv, modalidad="tradicional")
    except FileNotFoundError:
        logger.error("No se encontró el archivo de datos: %s", args.csv)
        sys.exit(1)
    except DataValidationError as e:
        logger.error("Datos inválidos en %s: %s", args.csv, e)
        sys.exit(1)

    if len(df) <= args.min_history:
        logger.error(
            "El dataset tiene %d sorteos; se necesitan más de %d para "
            "correr el backtest con --min-history=%d. Probá con un valor menor.",
            len(df),
            args.min_history,
            args.min_history,
        )
        sys.exit(1)

    strategies = default_strategies()

    logger.info(
        "Corriendo backtest walk-forward sobre %d sorteos (min_history=%d)...",
        len(df),
        args.min_history,
    )

    comparison_df = run_full_comparison(df, strategies, min_history=args.min_history)
    backtest_report = format_comparison_report(comparison_df)
    diagnostics_report = build_diagnostics_report(df)

    full_report = backtest_report + "\n\n" + diagnostics_report + "\n"

    print(full_report)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(full_report)
    logger.info("Reporte guardado en %s", args.output)


if __name__ == "__main__":
    main()
