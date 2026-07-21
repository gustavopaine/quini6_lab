"""
update_data.py

Actualiza data/raw/quini6_historico.csv con los sorteos nuevos
publicados desde la última corrida. Pensado para correr:

1. Manualmente antes de `final_runner.py`.
2. De forma desatendida (Programador de Tareas de Windows / cron) para
   que el dataset esté siempre al día sin intervención manual.

Uso:
    python update_data.py
    python update_data.py --csv data/raw/quini6_historico.csv --max-new-draws 10

Código de salida:
    0 = OK (con o sin sorteos nuevos)
    1 = error (red, parseo, o robots.txt no lo permite)
"""

import argparse
import logging
import sys

from src.logging_config import setup_logging

logger = setup_logging()

try:
    from src.data_updater import update_dataset, DataUpdateError
except ImportError as e:
    print(f"❌ Faltan dependencias para actualizar datos: {e}")
    print("   Instalá con: pip install -r requirements.txt")
    sys.exit(1)


def parse_args():
    parser = argparse.ArgumentParser(description="Actualiza el histórico de Quini 6 con el/los último(s) sorteo(s)")
    parser.add_argument(
        "--csv",
        type=str,
        default="data/raw/quini6_historico.csv",
        help="Ruta al CSV histórico a actualizar",
    )
    parser.add_argument(
        "--max-new-draws",
        type=int,
        default=20,
        help="Máximo de sorteos nuevos a agregar en una corrida (default: 20)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    print("🔄 Buscando sorteos nuevos de Quini 6...")

    try:
        result = update_dataset(csv_path=args.csv, max_new_draws=args.max_new_draws)
    except DataUpdateError as e:
        logger.error("Fallo la actualización: %s", e)
        print(f"❌ No se pudo actualizar el dataset: {e}")
        print("   El archivo CSV existente no fue modificado.")
        sys.exit(1)
    except Exception as e:
        logger.error("Error inesperado actualizando el dataset: %s", e, exc_info=True)
        print(f"❌ Error inesperado: {e}")
        print("   El archivo CSV existente no fue modificado.")
        sys.exit(1)

    if result["actualizado"]:
        print(f"✅ Se agregaron {result['sorteos_agregados']} sorteo(s) nuevo(s).")
        print(f"   Filas antes:  {result['filas_antes']}")
        print(f"   Filas después: {result['filas_despues']}")
        if result.get("duplicados_eliminados", 0) > 0:
            print(
                f"⚠️  Se eliminaron {result['duplicados_eliminados']} fila(s) con "
                f"fecha duplicada que ya tenía el CSV (no son sorteos nuevos "
                f"perdidos, eran filas repetidas)."
            )
        print(f"   Backup del CSV anterior: {result['backup_path']}")
        print(f"   Última fecha antes:   {result['ultima_fecha_antes']}")
        print(f"   Última fecha después: {result['ultima_fecha_despues']}")
        if result.get("errores"):
            print(f"⚠️  {len(result['errores'])} sorteo(s) no se pudieron procesar:")
            for err in result["errores"]:
                print(f"   - Sorteo {err['sorteo']} ({err['fecha']}): {err['error']}")
    else:
        print("ℹ️  El dataset ya está al día. No se agregó ningún sorteo nuevo.")

    print(
        "\n📌 Recordatorio: esta fuente es un agregador de terceros, no el "
        "extracto oficial. Ante cualquier duda sobre un resultado, "
        "verificá contra Lotería de Santa Fe (loteriasantafe.gov.ar)."
    )


if __name__ == "__main__":
    main()
