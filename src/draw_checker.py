"""
draw_checker.py

Módulo para comparar múltiples conjuntos de números con los resultados reales de un sorteo.
NO predice.
SOLO audita retrospectivamente.

Función doctrinaria:
- Transparencia operativa
- Registro histórico trazable
- Honestidad epistemológica
"""

def parse_combinacion(celda):
    """
    Convierte una cadena de combinación en lista de enteros.
    Ejemplo: '02-18-22-31-34-35' → [2, 18, 22, 31, 34, 35]
    """
    if not celda or celda == "":
        return []
    nums_str = str(celda).replace(" ", "").split("-")
    try:
        return [int(x) for x in nums_str]
    except ValueError:
        return []


def compare_sets_with_draw(sets_to_check: dict, draw_results: dict) -> dict:
    """
    Compara múltiples conjuntos de números con los resultados de un sorteo.
    
    Args:
        sets_to_check (dict): Diccionario con conjuntos a comparar
            Ejemplo: {"ensamble": [14, 25, 27, ...], "seleccion": [14, 15, ...]}
        draw_results (dict): Resultados reales del sorteo
            Ejemplo: {"tradicional": [14, 25, 27, ...], "la segunda": [...]}
    
    Returns:
        dict: Resultados de comparación por conjunto y modalidad
    """
    comparison = {}
    
    for set_name, numbers in sets_to_check.items():
        if not numbers:  # Si el conjunto está vacío
            continue
            
        comparison[set_name] = {}
        for mod, draw_numbers in draw_results.items():
            if len(draw_numbers) != 6:
                comparison[set_name][mod] = {"aciertos": 0, "numeros_acertados": []}
                continue
            
            # Calcular intersección (números acertados)
            aciertos = set(numbers) & set(draw_numbers)
            comparison[set_name][mod] = {
                "aciertos": len(aciertos),
                "numeros_acertados": sorted(list(aciertos))
            }
    
    return comparison


def generate_detailed_audit_report(comparison: dict, draw_date: str, draw_results: dict) -> str:
    """
    Genera un informe detallado de auditoría de la jugada contra un sorteo real.
    
    Args:
        comparison (dict): Resultados de la comparación
        draw_date (str): Fecha del sorteo (YYYY-MM-DD)
        draw_results (dict): Resultados reales del sorteo
    
    Returns:
        str: Informe formateado como string
    """
    lines = []
    lines.append("=" * 70)
    lines.append(f"🔍 AUDITORÍA DETALLADA DEL SORTEO {draw_date}")
    lines.append("=" * 70)
    
    # Mostrar resultados reales del sorteo
    lines.append("\n📊 RESULTADOS REALES DEL SORTEO:")
    for mod, numbers in draw_results.items():
        if len(numbers) == 6:
            lines.append(f"🔹 {mod.title()}: {sorted(numbers)}")
        else:
            lines.append(f"🔹 {mod.title()}: [ERROR: {numbers}]")
    
    lines.append("\n🎯 COMPARACIÓN DE CONJUNTOS GENERADOS POR EL SISTEMA:")
    
    # Comparar cada conjunto
    for set_name, results in comparison.items():
        # Formatear nombre amigable
        name_map = {
            "resultado_ensamble": "RESULTADO DEL ENSAMBLE",
            "seleccion_final": "SELECCIÓN FINAL APLICADA",
            "top_tradicional": "TOP 6 TRADICIONAL",
            "top_la_segunda": "TOP 6 LA SEGUNDA",
            "top_revancha": "TOP 6 REVANCHA",
            "top_siempre_sale": "TOP 6 SIEMPRE SALE"
        }
        display_name = name_map.get(set_name, set_name.upper())
        
        lines.append(f"\n📌 {display_name}:")
        total_aciertos = 0
        
        for mod, result in results.items():
            aciertos = result["aciertos"]
            numeros_acertados = result["numeros_acertados"]
            total_aciertos += aciertos
            
            status = "✅" if aciertos > 0 else "❌"
            lines.append(f"  {status} {mod.title()}: {aciertos} acierto(s)")
            if aciertos > 0:
                lines.append(f"     🎯 Números acertados: {numeros_acertados}")
        
        lines.append(f"  📊 TOTAL ACIERTOS: {total_aciertos}")
    
    lines.append("\n" + "=" * 70)
    lines.append("📌 Nota: Este informe es puramente retrospectivo.")
    lines.append("🚫 No implica capacidad predictiva del sistema.")
    lines.append("🎲 El azar sigue siendo el componente dominante del proceso.")
    lines.append("=" * 70)
    
    return "\n".join(lines)


def save_audit_to_file(report: str, filename: str = "output/audit_quini6.txt"):
    """
    Guarda el informe de auditoría en un archivo de texto.
    
    Args:
        report (str): Informe generado
        filename (str): Ruta del archivo de salida
    """
    import os
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    with open(filename, "a", encoding="utf-8") as f:
        f.write(report + "\n\n")
    
    print(f"✅ Informe de auditoría guardado en: {filename}")