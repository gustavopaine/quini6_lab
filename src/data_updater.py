"""
data_updater.py

Actualiza automáticamente data/raw/quini6_historico.csv con los sorteos
nuevos publicados desde la última vez que se corrió el sistema.

FUENTE DE DATOS Y SU LIMITACIÓN CONOCIDA:
    El sitio oficial (loteriasantafe.gov.ar, organismo que realiza el
    sorteo) bloquea explícitamente el acceso automatizado en su
    robots.txt. Por eso este módulo usa como fuente
    https://www.tujugada.com.ar/quini6.asp, un agregador de terceros
    que permite acceso automatizado (robots.txt lo autoriza) y publica
    los mismos resultados. El propio sitio aclara: "En caso de
    discrepancia entre nuestros datos y el extracto oficial, tendrá
    validez este último". Este módulo hereda esa misma limitación: es
    una fuente de conveniencia, no la fuente de verdad legal. Ante
    cualquier duda sobre un resultado, verificar contra el extracto
    oficial de Lotería de Santa Fe.

RESPETO POR EL SITIO FUENTE:
    - Se verifica robots.txt en tiempo de ejecución antes de cada
      request (no se asume permiso una vez y ya).
    - Se usa un User-Agent identificable.
    - Se espera (rate limit) entre requests sucesivos.
    - Nunca se hacen más requests que sorteos faltantes + 1.

VALIDACIÓN ANTES DE ESCRIBIR:
    Ningún sorteo se agrega al CSV histórico sin pasar la misma
    validación que usa src/data_loader.py (6 números únicos, rango
    0-45, fecha válida). Si el parseo falla o los datos no validan, se
    descarta ese sorteo y se informa el error -- nunca se escribe data
    dudosa silenciosamente.
"""

from __future__ import annotations

import logging
import re
import time
import urllib.robotparser
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from urllib.parse import urlparse

import pandas as pd

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "Este módulo requiere 'requests' y 'beautifulsoup4'. "
        "Instalá con: pip install -r requirements.txt"
    ) from e

logger = logging.getLogger("quini6_lab.data_updater")

SOURCE_BASE_URL = "https://www.tujugada.com.ar/quini6.asp"
USER_AGENT = "quini6_lab-data-updater/1.0 (uso personal, no comercial)"
REQUEST_TIMEOUT_SECONDS = 15
RATE_LIMIT_SECONDS = 1.5

# Mapeo: label tal como aparece en la página fuente -> columna del CSV
MODALITY_LABELS = {
    "TRADICIONAL": "tradicional",
    "SEGUNDA VUELTA": "la_segunda",
    "REVANCHA": "revancha",
    "SIEMPRE SALE": "siempre_sale",
}

CSV_COLUMNS = ["fecha", "tradicional", "la_segunda", "revancha", "siempre_sale", "concurso"]


class DataUpdateError(Exception):
    """Error al intentar actualizar el dataset (red, parseo o validación)."""


@dataclass
class DrawRecord:
    sorteo_numero: int
    fecha: date
    numeros: dict  # {"tradicional": [int, int, ...], ...}


# ============================================================
# RESPETO DE ROBOTS.TXT
# ============================================================


def _robots_allow(url: str) -> bool:
    """
    Verifica en tiempo real si robots.txt permite acceder a `url`.

    OJO: no se usa RobotFileParser.read() directamente, porque internamente
    hace un urllib.request.urlopen() SIN header User-Agent personalizado.
    Varios sitios (o su CDN/WAF) bloquean ese tipo de request genérica
    con un 403, y RobotFileParser interpreta un 401/403 como "prohibido
    todo" (disallow_all=True) -- un falso negativo que bloquearía sitios
    que en realidad sí permiten el acceso. Por eso el archivo se
    descarga con requests (mismo User-Agent identificable que el resto
    del módulo) y se lo pasamos ya parseado a RobotFileParser.
    """
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(robots_url)

    try:
        resp = requests.get(
            robots_url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT_SECONDS
        )
        if resp.status_code == 404:
            # Sin robots.txt publicado: por convención, se asume todo permitido.
            return True
        resp.raise_for_status()
        rp.parse(resp.text.splitlines())
    except requests.RequestException as e:
        # v1.5.0: si no se puede leer robots.txt (error de red o del
        # servidor), NO se asume permiso: se informa y no se descarga.
        logger.warning("No se pudo leer %s (%s). Por precaución no se accede.", robots_url, e)
        return False

    return rp.can_fetch(USER_AGENT, url)


# ============================================================
# FETCH HTTP CON REINTENTOS
# ============================================================


def _fetch_html(url: str, max_retries: int = 2) -> str:
    if not _robots_allow(url):
        raise DataUpdateError(
            f"robots.txt de {url} no permite el acceso automatizado. No se realiza la solicitud."
        )

    headers = {"User-Agent": USER_AGENT}
    last_error = None
    for attempt in range(1, max_retries + 2):
        try:
            resp = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as e:
            last_error = e
            logger.warning("Intento %d/%d falló para %s: %s", attempt, max_retries + 1, url, e)
            if attempt <= max_retries:
                time.sleep(2**attempt)  # backoff exponencial simple

    raise DataUpdateError(f"No se pudo obtener {url} tras {max_retries + 1} intentos: {last_error}")


# ============================================================
# PARSEO DEL HTML
# ============================================================


def parse_draw_page(html: str) -> DrawRecord:
    """
    Extrae sorteo_numero, fecha y los 6 números de cada modalidad de la
    página HTML de un sorteo individual.

    Lanza DataUpdateError con un mensaje claro si la estructura de la
    página no coincide con lo esperado (por ejemplo, si el sitio fuente
    cambió su diseño) en vez de devolver datos parciales o incorrectos.
    """
    soup = BeautifulSoup(html, "html.parser")

    header_match = re.search(
        r"QUINI\s*6\s*Nro:?\s*(\d+)\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})",
        soup.get_text(" ", strip=True),
        re.IGNORECASE,
    )
    if not header_match:
        raise DataUpdateError(
            "No se encontró el encabezado 'QUINI 6 Nro: ... - DD/MM/AAAA' "
            "en la página. El sitio fuente pudo haber cambiado de formato."
        )

    sorteo_numero = int(header_match.group(1))
    dia, mes, anio = (int(header_match.group(i)) for i in (2, 3, 4))
    try:
        fecha = date(anio, mes, dia)
    except ValueError as e:
        raise DataUpdateError(f"Fecha inválida en el encabezado: {dia}/{mes}/{anio} ({e})") from e

    tables = soup.find_all("table")
    numeros_por_modalidad = {}

    for i, table in enumerate(tables):
        label_text = table.get_text(strip=True).upper()
        target_col = MODALITY_LABELS.get(label_text)
        if target_col is None or target_col in numeros_por_modalidad:
            continue  # no es una tabla-etiqueta de modalidad, o ya la extrajimos

        if i + 1 >= len(tables):
            raise DataUpdateError(
                f"Se encontró la etiqueta '{label_text}' pero no hay una "
                f"tabla de números a continuación."
            )

        numbers_table = tables[i + 1]
        cell_texts = [c.get_text(strip=True) for c in numbers_table.find_all(["td", "th"])]
        numeros = [int(t) for t in cell_texts if t.isdigit()]

        if len(numeros) != 6:
            raise DataUpdateError(
                f"Se esperaban 6 números para '{label_text}', se "
                f"encontraron {len(numeros)}: {numeros}"
            )

        numeros_por_modalidad[target_col] = sorted(numeros)

    faltantes = set(MODALITY_LABELS.values()) - set(numeros_por_modalidad.keys())
    if faltantes:
        raise DataUpdateError(f"No se pudieron extraer todas las modalidades. Faltan: {faltantes}")

    return DrawRecord(sorteo_numero=sorteo_numero, fecha=fecha, numeros=numeros_por_modalidad)


def parse_sorteo_list(html: str) -> list:
    """
    Extrae la lista de (sorteo_numero, fecha, url) de la sección
    'RESULTADOS ANTERIORES' de la página. Se usa para detectar si hay
    sorteos más nuevos que el último registrado en el CSV local.
    """
    soup = BeautifulSoup(html, "html.parser")
    entries = []

    for link in soup.find_all("a", href=True):
        text = link.get_text(strip=True)
        match = re.match(
            r"SORTEO\s*NRO\.?\s*(\d+)\s*del:?\s*(\d{1,2})/(\d{1,2})/(\d{4})", text, re.IGNORECASE
        )
        if not match:
            continue
        sorteo_numero = int(match.group(1))
        dia, mes, anio = (int(match.group(i)) for i in (2, 3, 4))
        try:
            fecha = date(anio, mes, dia)
        except ValueError:
            continue
        href = link["href"]
        url = href if href.startswith("http") else f"https://www.tujugada.com.ar/{href.lstrip('/')}"
        entries.append((sorteo_numero, fecha, url))

    return entries


# ============================================================
# VALIDACIÓN (mismo criterio que src/data_loader.py)
# ============================================================


def _validate_draw_record(record: DrawRecord) -> None:
    for modalidad, numeros in record.numeros.items():
        if len(set(numeros)) != 6:
            raise DataUpdateError(
                f"Sorteo {record.sorteo_numero} ({record.fecha}): números "
                f"duplicados en '{modalidad}': {numeros}"
            )
        for n in numeros:
            if not (0 <= n <= 45):
                raise DataUpdateError(
                    f"Sorteo {record.sorteo_numero} ({record.fecha}): número "
                    f"fuera de rango en '{modalidad}': {n}"
                )


def _record_to_csv_row(record: DrawRecord) -> dict:
    row = {"fecha": record.fecha.strftime("%Y-%m-%d")}
    for col in ["tradicional", "la_segunda", "revancha", "siempre_sale"]:
        row[col] = "-".join(f"{n:02d}" for n in record.numeros[col])
    row["concurso"] = record.sorteo_numero
    return row


# ============================================================
# LECTURA / ESCRITURA DEL CSV HISTÓRICO
# ============================================================


def _read_existing_csv(csv_path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_path, dtype=str)
    except FileNotFoundError:
        df = pd.DataFrame(columns=CSV_COLUMNS)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def _last_date_in_csv(df: pd.DataFrame) -> Optional[date]:
    if df.empty or "fecha" not in df.columns:
        return None
    fechas_validas = pd.to_datetime(df["fecha"], format="%Y-%m-%d", errors="coerce").dropna()
    if fechas_validas.empty:
        return None
    return fechas_validas.max().date()


# ============================================================
# API PRINCIPAL
# ============================================================


def update_dataset(
    csv_path: str = "data/raw/quini6_historico.csv",
    max_new_draws: int = 20,
) -> dict:
    """
    Punto de entrada principal: revisa si hay sorteos nuevos y los
    agrega al CSV histórico. Es segura de correr repetidas veces
    (idempotente): si no hay sorteos nuevos, no modifica el archivo.

    Args:
        csv_path: ruta al CSV histórico.
        max_new_draws: tope de sorteos nuevos a agregar en una sola
            corrida (protección ante un CSV muy desactualizado que
            generaría demasiados requests de una vez).

    Returns:
        dict con el resumen de la operación.
    """
    existing_df = _read_existing_csv(csv_path)
    last_date = _last_date_in_csv(existing_df)

    logger.info("Última fecha en el dataset local: %s", last_date or "dataset vacío")

    latest_html = _fetch_html(SOURCE_BASE_URL)
    sorteo_list = parse_sorteo_list(latest_html)

    # También agregamos el sorteo de la portada (no siempre está listado
    # en 'RESULTADOS ANTERIORES' porque es el actual).
    latest_record_from_header = re.search(
        r"QUINI\s*6\s*Nro:?\s*(\d+)\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})",
        BeautifulSoup(latest_html, "html.parser").get_text(" ", strip=True),
        re.IGNORECASE,
    )
    if latest_record_from_header:
        n = int(latest_record_from_header.group(1))
        d = date(
            int(latest_record_from_header.group(4)),
            int(latest_record_from_header.group(3)),
            int(latest_record_from_header.group(2)),
        )
        if not any(s == n for s, _, _ in sorteo_list):
            sorteo_list.append((n, d, SOURCE_BASE_URL))

    if last_date is not None:
        pending = sorted(
            [(n, d, u) for n, d, u in sorteo_list if d > last_date],
            key=lambda x: x[1],
        )
    else:
        pending = sorted(sorteo_list, key=lambda x: x[1])

    if not pending:
        logger.info("No hay sorteos nuevos. El dataset ya está actualizado.")
        return {
            "actualizado": False,
            "sorteos_agregados": 0,
            "ultima_fecha_antes": last_date,
            "ultima_fecha_despues": last_date,
        }

    if len(pending) > max_new_draws:
        logger.warning(
            "Hay %d sorteos nuevos, se procesan solo los primeros %d "
            "(subí max_new_draws o corré de nuevo para completar).",
            len(pending),
            max_new_draws,
        )
        pending = pending[:max_new_draws]

    new_rows = []
    errors = []
    for sorteo_numero, fecha_sorteo, url in pending:
        try:
            html = latest_html if url == SOURCE_BASE_URL and not new_rows else _fetch_html(url)
            record = parse_draw_page(html)
            _validate_draw_record(record)
            new_rows.append(_record_to_csv_row(record))
            logger.info(
                "Sorteo %s (%s) agregado correctamente.", record.sorteo_numero, record.fecha
            )
        except DataUpdateError as e:
            logger.error(
                "No se pudo procesar el sorteo %s (%s): %s", sorteo_numero, fecha_sorteo, e
            )
            errors.append({"sorteo": sorteo_numero, "fecha": str(fecha_sorteo), "error": str(e)})
        time.sleep(RATE_LIMIT_SECONDS)

    if not new_rows:
        raise DataUpdateError(f"No se pudo agregar ningún sorteo nuevo. Errores: {errors}")

    rows_before = len(existing_df)
    unique_dates_before = existing_df["fecha"].nunique() if "fecha" in existing_df.columns else 0
    duplicated_rows_in_existing = rows_before - unique_dates_before

    # Conflictos: una fecha que ya existe con números DISTINTOS a los descargados.
    # Nunca se pisa en silencio: se conserva el dato existente y se informa,
    # para que la corrección (si corresponde) sea explícita y auditable.
    conflicts = []
    if "fecha" in existing_df.columns:
        existing_by_date = existing_df.set_index("fecha")
        for r in new_rows:
            if r["fecha"] in existing_by_date.index:
                old = existing_by_date.loc[[r["fecha"]]].iloc[0]
                diffs = [
                    c
                    for c in ["tradicional", "la_segunda", "revancha", "siempre_sale"]
                    if str(old.get(c)) != str(r[c])
                ]
                if diffs:
                    conflicts.append({"fecha": r["fecha"], "modalidades": diffs})
                    logger.warning(
                        "Conflicto en %s (%s): se conserva el dato existente.", r["fecha"], diffs
                    )
    if "concurso" not in existing_df.columns:
        existing_df = existing_df.assign(concurso=pd.NA)

    updated_df = pd.concat([existing_df, pd.DataFrame(new_rows)], ignore_index=True)
    updated_df = updated_df.drop_duplicates(subset=["fecha"], keep="first")
    updated_df["_fecha_dt"] = pd.to_datetime(
        updated_df["fecha"], format="%Y-%m-%d", errors="coerce"
    )
    updated_df = (
        updated_df.sort_values("_fecha_dt").drop(columns=["_fecha_dt"]).reset_index(drop=True)
    )
    updated_df = updated_df[CSV_COLUMNS]

    rows_after = len(updated_df)

    # --------------------------------------------------------------
    # SALVAGUARDA CRÍTICA: nunca escribir un archivo con MENOS filas
    # que el original menos lo esperado. Si el archivo existente tenía
    # fechas duplicadas, avisamos explícitamente y hacemos backup ANTES
    # de tocar nada. Si la reducción es mayor a lo que explican los
    # duplicados detectados, algo no cuadra: se aborta sin escribir.
    # --------------------------------------------------------------
    max_rows_explicable = unique_dates_before + len(new_rows)
    if rows_after < max_rows_explicable - 1:  # -1 de margen por bordes de fecha compartida
        raise DataUpdateError(
            f"Abortado por seguridad: el archivo resultante tendría {rows_after} "
            f"filas, menos de lo explicable por deduplicación normal "
            f"({unique_dates_before} fechas únicas existentes + {len(new_rows)} "
            f"nuevas = {max_rows_explicable}). No se modificó el CSV. Revisar "
            f"manualmente antes de reintentar."
        )

    if duplicated_rows_in_existing > 0:
        logger.warning(
            "El CSV existente tenía %d fila(s) con fecha duplicada (de %d "
            "totales, %d fechas únicas). Se eliminarán al guardar.",
            duplicated_rows_in_existing,
            rows_before,
            unique_dates_before,
        )

    # Backup con timestamp ANTES de sobrescribir, siempre, sin excepción.
    backup_path = f"{csv_path}.bak-{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        existing_df_original_order = _read_existing_csv(csv_path)
        existing_df_original_order.to_csv(backup_path, index=False)
        logger.info("Backup del CSV anterior guardado en: %s", backup_path)
    except OSError as e:
        raise DataUpdateError(
            f"No se pudo crear el backup en {backup_path} ({e}). "
            f"No se modificó el CSV original por seguridad."
        ) from e

    updated_df.to_csv(csv_path, index=False)

    new_last_date = _last_date_in_csv(updated_df)
    logger.info(
        "Dataset actualizado: %d fila(s) -> %d fila(s) (%d sorteo(s) nuevo(s), "
        "%d duplicado(s) eliminado(s)). Última fecha: %s. Backup: %s",
        rows_before,
        rows_after,
        len(new_rows),
        duplicated_rows_in_existing,
        new_last_date,
        backup_path,
    )

    return {
        "actualizado": True,
        "sorteos_agregados": len(new_rows),
        "filas_antes": rows_before,
        "filas_despues": rows_after,
        "duplicados_eliminados": duplicated_rows_in_existing,
        "backup_path": backup_path,
        "ultima_fecha_antes": last_date,
        "ultima_fecha_despues": new_last_date,
        "errores": errors,
        "conflictos": conflicts,
    }
