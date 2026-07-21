"""
logging_config.py

Configuración centralizada de logging para todo el proyecto.
Los prints con emojis en los reportes (final_runner, backtesting, etc.)
se mantienen tal cual porque son la SALIDA del sistema (el informe que
lee el usuario). El logging, en cambio, es para diagnóstico técnico:
errores, advertencias y trazabilidad de ejecución -- va a un archivo
separado además de consola, así queda registro aunque el usuario no
haya visto el mensaje en pantalla.
"""

import logging
import os


def setup_logging(log_dir: str = "output", level: int = logging.INFO) -> logging.Logger:
    """
    Configura logging a consola (solo WARNING+) y a archivo (todo INFO+).
    Idempotente: si ya se configuró en este proceso, no duplica handlers.
    """
    logger = logging.getLogger("quini6_lab")
    if logger.handlers:
        return logger

    logger.setLevel(level)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    try:
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(
            os.path.join(log_dir, "quini6_lab.log"), encoding="utf-8"
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        # Si no se puede escribir el log a disco (permisos, disco lleno),
        # el sistema sigue funcionando solo con logging a consola.
        logger.warning("No se pudo crear el archivo de log en '%s'.", log_dir)

    return logger
