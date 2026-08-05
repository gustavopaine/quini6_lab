import final_runner
from src import draw_checker


def test_final_runner_reuses_draw_checker_parse_combinacion():
    """
    Regresión: final_runner.py tenía su propia copia casi idéntica de
    parse_combinacion(), duplicada con la de src/draw_checker.py (con
    una diferencia menor de implementación -- pd.isna() vs. chequeo por
    truthy -- que no cambiaba el resultado pero sí el riesgo de que
    divergieran si alguien corregía un caso borde en una sin tocar la
    otra). Ahora final_runner.py importa la misma función en vez de
    redefinirla; este test falla si alguien vuelve a duplicarla.
    """
    assert final_runner.parse_combinacion is draw_checker.parse_combinacion
