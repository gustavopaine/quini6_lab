"""
Tests de src/data_updater.py.

IMPORTANTE: ninguno de estos tests hace requests de red reales. Se usa
HTML sintético que reproduce fielmente la estructura observada en la
fuente real (tablas: etiqueta de modalidad -> tabla de 6 números ->
tabla de premios -> ... -> 'POZO EXTRA' con números repetidos sin
etiqueta propia), para poder testear el parser de forma determinista y
rápida. Si el sitio fuente cambia su estructura, estos tests NO lo
detectarían -- solo validan que el parser funciona contra el formato
que se relevó al momento de escribir este módulo.
"""

import os

import pytest

from src.data_updater import (
    parse_draw_page,
    parse_sorteo_list,
    _validate_draw_record,
    _record_to_csv_row,
    _robots_allow,
    DataUpdateError,
    DrawRecord,
)
from datetime import date


class FakeResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            import src.data_updater as du

            raise du.requests.HTTPError(f"status {self.status_code}")


SAMPLE_DRAW_HTML = """
<html><body>
<p>QUINI 6 Nro: 3392 - 19/7/2026</p>

<table><tr><td>TRADICIONAL</td></tr></table>
<table><tr><td>5</td><td>17</td><td>27</td><td>28</td><td>31</td><td>45</td></tr></table>
<table><tr><td>PREMIOS TRADICIONAL</td></tr></table>
<table><tr><td>6 Nros.</td><td>Vac.</td><td>$ 4.824.893.380</td></tr></table>

<table><tr><td>SEGUNDA VUELTA</td></tr></table>
<table><tr><td>8</td><td>21</td><td>23</td><td>33</td><td>36</td><td>41</td></tr></table>
<table><tr><td>PREMIOS 2DA VUELTA</td></tr></table>

<table><tr><td>REVANCHA</td></tr></table>
<table><tr><td>4</td><td>10</td><td>14</td><td>17</td><td>25</td><td>32</td></tr></table>
<table><tr><td>PREMIOS REVANCHA</td></tr></table>

<table><tr><td>SIEMPRE SALE</td></tr></table>
<table><tr><td>4</td><td>14</td><td>18</td><td>19</td><td>28</td><td>29</td></tr></table>
<table><tr><td>PREMIOS SIEMPRE SALE</td></tr></table>

<table><tr><td>POZO EXTRA</td></tr></table>
<table><tr><td>5</td><td>17</td><td>27</td><td>28</td><td>31</td><td>45</td></tr></table>
<table><tr><td>8</td><td>21</td><td>23</td><td>33</td><td>36</td><td>41</td></tr></table>
<table><tr><td>4</td><td>10</td><td>14</td><td>17</td><td>25</td><td>32</td></tr></table>
<table><tr><td>PREMIOS POZO EXTRA</td></tr></table>
</body></html>
"""

SAMPLE_LIST_HTML = """
<html><body>
<a href="quini6.asp">SORTEO NRO. 3392 del: 19/7/2026</a>
<a href="quini6.asp?sorteo=3391">SORTEO NRO. 3391 del: 16/7/2026</a>
<a href="quini6.asp?sorteo=3390">SORTEO NRO. 3390 del: 12/7/2026</a>
<a href="/otro-link.asp">No es un sorteo</a>
</body></html>
"""

# En el sitio real, la página base (SOURCE_BASE_URL) contiene AMBAS
# cosas en el mismo documento: la tabla de números del sorteo actual Y
# el listado de "RESULTADOS ANTERIORES" al pie. Este fixture combinado
# refleja eso, para que update_dataset() (que reutiliza el HTML ya
# descargado de la portada en vez de pedirlo dos veces) se comporte
# igual en el test que en producción.
COMBINED_HOMEPAGE_HTML = SAMPLE_DRAW_HTML.replace("</body></html>", "") + SAMPLE_LIST_HTML.replace(
    "<html><body>", ""
)


def test_parse_draw_page_extracts_sorteo_and_fecha():
    record = parse_draw_page(SAMPLE_DRAW_HTML)
    assert record.sorteo_numero == 3392
    assert record.fecha == date(2026, 7, 19)


def test_parse_draw_page_extracts_all_modalities_sorted():
    record = parse_draw_page(SAMPLE_DRAW_HTML)
    assert record.numeros["tradicional"] == [5, 17, 27, 28, 31, 45]
    assert record.numeros["la_segunda"] == [8, 21, 23, 33, 36, 41]
    assert record.numeros["revancha"] == [4, 10, 14, 17, 25, 32]
    assert record.numeros["siempre_sale"] == [4, 14, 18, 19, 28, 29]


def test_parse_draw_page_ignores_pozo_extra_duplicated_numbers():
    """
    Regresión: las tablas bajo 'POZO EXTRA' repiten los números de
    tradicional/la_segunda/revancha sin etiqueta propia. El parser no
    debe confundirlas con una segunda ocurrencia de esas modalidades.
    """
    record = parse_draw_page(SAMPLE_DRAW_HTML)
    assert len(record.numeros) == 4  # exactamente las 4 modalidades esperadas


def test_parse_draw_page_missing_header_raises():
    with pytest.raises(DataUpdateError):
        parse_draw_page("<html><body>Sin encabezado QUINI</body></html>")


def test_parse_draw_page_wrong_number_count_raises():
    bad_html = SAMPLE_DRAW_HTML.replace(
        "<td>5</td><td>17</td><td>27</td><td>28</td><td>31</td><td>45</td>",
        "<td>5</td><td>17</td>",  # solo 2 números en vez de 6
        1,
    )
    with pytest.raises(DataUpdateError):
        parse_draw_page(bad_html)


def test_parse_sorteo_list_extracts_entries():
    entries = parse_sorteo_list(SAMPLE_LIST_HTML)
    numeros = [e[0] for e in entries]
    assert numeros == [3392, 3391, 3390]
    assert entries[0][1] == date(2026, 7, 19)


def test_validate_draw_record_rejects_duplicate_numbers():
    record = DrawRecord(
        sorteo_numero=1,
        fecha=date(2026, 1, 1),
        numeros={
            "tradicional": [1, 1, 2, 3, 4, 5],  # duplicado
            "la_segunda": [1, 2, 3, 4, 5, 6],
            "revancha": [1, 2, 3, 4, 5, 6],
            "siempre_sale": [1, 2, 3, 4, 5, 6],
        },
    )
    with pytest.raises(DataUpdateError):
        _validate_draw_record(record)


def test_validate_draw_record_rejects_out_of_range():
    record = DrawRecord(
        sorteo_numero=1,
        fecha=date(2026, 1, 1),
        numeros={
            "tradicional": [1, 2, 3, 4, 5, 99],  # fuera de rango
            "la_segunda": [1, 2, 3, 4, 5, 6],
            "revancha": [1, 2, 3, 4, 5, 6],
            "siempre_sale": [1, 2, 3, 4, 5, 6],
        },
    )
    with pytest.raises(DataUpdateError):
        _validate_draw_record(record)


def test_record_to_csv_row_formats_zero_padded():
    record = DrawRecord(
        sorteo_numero=3392,
        fecha=date(2026, 7, 19),
        numeros={
            "tradicional": [5, 17, 27, 28, 31, 45],
            "la_segunda": [8, 21, 23, 33, 36, 41],
            "revancha": [4, 10, 14, 17, 25, 32],
            "siempre_sale": [4, 14, 18, 19, 28, 29],
        },
    )
    row = _record_to_csv_row(record)
    assert row["fecha"] == "2026-07-19"
    assert row["tradicional"] == "05-17-27-28-31-45"
    assert row["siempre_sale"] == "04-14-18-19-28-29"


def test_update_dataset_appends_new_draw_without_network(tmp_path, monkeypatch):
    """
    Integración completa de update_dataset(), simulando la red con
    monkeypatch para no depender de internet ni del sitio real en los
    tests. Verifica que: agrega el sorteo nuevo, no duplica si se corre
    de nuevo, y preserva el formato de columnas del CSV.
    """
    import src.data_updater as du

    csv_path = tmp_path / "historico.csv"
    csv_path.write_text(
        "fecha,tradicional,la_segunda,revancha,siempre_sale\n"
        "2026-07-16,19-22-25-30-37-42,01-05-16-21-33-34,04-18-22-31-34-39,03-21-31-34-37-42\n",
        encoding="utf-8",
    )

    def fake_fetch_html(url):
        return COMBINED_HOMEPAGE_HTML if url == du.SOURCE_BASE_URL else SAMPLE_DRAW_HTML

    monkeypatch.setattr(du, "_fetch_html", fake_fetch_html)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)  # sin esperas en el test

    result = du.update_dataset(csv_path=str(csv_path))

    assert result["actualizado"] is True
    assert result["sorteos_agregados"] >= 1
    assert result["duplicados_eliminados"] == 0
    assert os.path.exists(result["backup_path"])

    updated = du._read_existing_csv(str(csv_path))
    assert "2026-07-19" in updated["fecha"].tolist()
    assert list(updated.columns) == du.CSV_COLUMNS

    # Segunda corrida: no debe agregar nada nuevo (idempotencia)
    result2 = du.update_dataset(csv_path=str(csv_path))
    assert result2["actualizado"] is False
    assert result2["sorteos_agregados"] == 0


def test_update_dataset_deduplicates_existing_rows_with_backup_and_warning(tmp_path, monkeypatch):
    """
    Regresión del caso real encontrado en producción: un CSV existente
    con filas de fecha duplicada (dataset de ejemplo del repo original,
    162 filas / 69 fechas únicas) se deduplica al agregar sorteos
    nuevos. Esto es correcto (evita contar el mismo sorteo dos veces),
    pero DEBE: 1) crear un backup del archivo previo, 2) informar
    cuántas filas se eliminaron, para que nunca sea una sorpresa
    silenciosa.
    """
    import src.data_updater as du

    csv_path = tmp_path / "historico.csv"
    # Mismo sorteo repetido 3 veces (como se encontró en el dataset real)
    csv_path.write_text(
        "fecha,tradicional,la_segunda,revancha,siempre_sale\n"
        "2026-07-16,19-22-25-30-37-42,01-05-16-21-33-34,04-18-22-31-34-39,03-21-31-34-37-42\n"
        "2026-07-16,19-22-25-30-37-42,01-05-16-21-33-34,04-18-22-31-34-39,03-21-31-34-37-42\n"
        "2026-07-16,19-22-25-30-37-42,01-05-16-21-33-34,04-18-22-31-34-39,03-21-31-34-37-42\n",
        encoding="utf-8",
    )

    def fake_fetch_html(url):
        return COMBINED_HOMEPAGE_HTML if url == du.SOURCE_BASE_URL else SAMPLE_DRAW_HTML

    monkeypatch.setattr(du, "_fetch_html", fake_fetch_html)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)

    result = du.update_dataset(csv_path=str(csv_path))

    assert result["actualizado"] is True
    assert result["duplicados_eliminados"] == 2  # 3 filas -> 1 fecha única
    assert result["filas_antes"] == 3
    assert result["filas_despues"] == 2  # 1 fecha vieja única + 1 sorteo nuevo
    assert os.path.exists(result["backup_path"])

    # El backup preserva las 3 filas originales (incluidos los duplicados)
    backup_df = du._read_existing_csv(result["backup_path"])
    assert len(backup_df) == 3


def test_robots_allow_uses_custom_user_agent_not_blocked_by_waf(monkeypatch):
    """
    Regresión: RobotFileParser.read() hace un urlopen SIN User-Agent
    personalizado internamente. Si el sitio (o su WAF) bloquea ese tipo
    de request genérica con 403, robotparser interpreta "prohibido
    todo" por defecto -- un falso negativo. _robots_allow() debe evitar
    esto descargando robots.txt con nuestro propio requests.get() (con
    User-Agent identificable) en vez de delegarle el fetch a
    RobotFileParser.read().
    """
    import src.data_updater as du

    def fake_get(url, headers=None, timeout=None):
        # Solo responde 200 con contenido válido si el caller mandó
        # nuestro User-Agent identificable (simula un WAF que bloquea
        # requests "genéricas" sin UA reconocible).
        if headers and headers.get("User-Agent") == du.USER_AGENT:
            return FakeResponse(200, "User-agent: *\nAllow: /\nDisallow: /data/\n")
        return FakeResponse(403)

    monkeypatch.setattr(du.requests, "get", fake_get)

    assert _robots_allow("https://ejemplo.test/quini6.asp") is True


def test_fetch_html_returns_text_on_first_successful_attempt(monkeypatch):
    import src.data_updater as du

    calls = []

    def fake_get(url, headers=None, timeout=None):
        calls.append(url)
        if url.endswith("robots.txt"):
            return FakeResponse(200, "User-agent: *\nAllow: /\n")
        return FakeResponse(200, "<html>ok</html>")

    monkeypatch.setattr(du.requests, "get", fake_get)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)

    result = du._fetch_html("https://ejemplo.test/quini6.asp")

    assert result == "<html>ok</html>"
    assert calls.count("https://ejemplo.test/quini6.asp") == 1


def test_fetch_html_retries_after_transient_failure_and_succeeds(monkeypatch):
    import src.data_updater as du

    page_call_count = {"n": 0}

    def fake_get(url, headers=None, timeout=None):
        if url.endswith("robots.txt"):
            return FakeResponse(200, "User-agent: *\nAllow: /\n")
        page_call_count["n"] += 1
        if page_call_count["n"] == 1:
            raise du.requests.RequestException("timeout simulado")
        return FakeResponse(200, "<html>ok tras reintento</html>")

    monkeypatch.setattr(du.requests, "get", fake_get)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)

    result = du._fetch_html("https://ejemplo.test/quini6.asp")

    assert result == "<html>ok tras reintento</html>"
    assert page_call_count["n"] > 1


def test_fetch_html_raises_data_update_error_when_all_retries_fail(monkeypatch):
    import src.data_updater as du

    page_call_count = {"n": 0}

    def fake_get(url, headers=None, timeout=None):
        if url.endswith("robots.txt"):
            return FakeResponse(200, "User-agent: *\nAllow: /\n")
        page_call_count["n"] += 1
        raise du.requests.RequestException("fallo persistente simulado")

    monkeypatch.setattr(du.requests, "get", fake_get)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)

    with pytest.raises(du.DataUpdateError):
        du._fetch_html("https://ejemplo.test/quini6.asp", max_retries=1)

    # max_retries=1 debe traducirse en exactamente 2 intentos de página (el
    # inicial + 1 reintento) -- sin esto, un regreso a max_retries ignorado
    # o un off-by-one seguiría levantando DataUpdateError y pasando el test.
    assert page_call_count["n"] == 2


def test_fetch_html_raises_data_update_error_when_robots_txt_disallows(monkeypatch):
    import src.data_updater as du

    calls = []

    def fake_get(url, headers=None, timeout=None):
        calls.append(url)
        return FakeResponse(200, "User-agent: *\nDisallow: /\n")

    monkeypatch.setattr(du.requests, "get", fake_get)
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)

    with pytest.raises(du.DataUpdateError):
        du._fetch_html("https://ejemplo.test/quini6.asp")

    assert calls == ["https://ejemplo.test/robots.txt"]


def test_robots_unreachable_means_no_access(monkeypatch):
    """v1.5.0: si robots.txt no se puede leer, no se asume permiso."""
    import requests

    import src.data_updater as du

    def boom(*a, **k):
        raise requests.ConnectionError("sin red")

    monkeypatch.setattr(du.requests, "get", boom)
    assert du._robots_allow("https://ejemplo.test/quini6.asp") is False


def test_update_dataset_writes_concurso_column(tmp_path, monkeypatch):
    import src.data_updater as du

    csv_path = tmp_path / "historico.csv"
    csv_path.write_text(
        "fecha,tradicional,la_segunda,revancha,siempre_sale\n"
        "2026-07-16,19-22-25-30-37-42,01-05-16-21-33-34,04-18-22-31-34-39,03-21-31-34-37-42\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        du,
        "_fetch_html",
        lambda url: COMBINED_HOMEPAGE_HTML if url == du.SOURCE_BASE_URL else SAMPLE_DRAW_HTML,
    )
    monkeypatch.setattr(du.time, "sleep", lambda *_: None)
    result = du.update_dataset(csv_path=str(csv_path))
    updated = du._read_existing_csv(str(csv_path))
    assert "concurso" in updated.columns
    new_row = updated[updated["fecha"] == "2026-07-19"].iloc[0]
    assert str(new_row["concurso"]).strip() not in ("", "nan", "<NA>")
    assert result["conflictos"] == []
