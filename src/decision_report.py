"""
decision_report.py

Genera el informe final del sistema de decisión bajo incertidumbre.
NO justifica resultados.
EXPLICA estados, métricas, políticas y contexto histórico por modalidad.
"""

from datetime import datetime


NUMBER_EMOJI = ["0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]


def generate_decision_report(
    ensemble_df,
    decision_validity,
    exploration_result,
    stability_metrics,
    dataset_diagnostics_by_modalidad=None,  # ← Nuevo parámetro opcional
    strategy_used=None,
):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # is not None (no truthy check): exploration_policy.py solo pone
    # 'selection' en None cuando la acción es ABSTAIN -- una lista vacía
    # (si alguna vez ocurriera junto a una acción que no es ABSTAIN) no debe
    # confundirse con una abstención real, aunque ambas sean "falsy" en
    # Python.
    has_selection = exploration_result.get("selection") is not None

    lines = []

    lines.append("📄 INFORME DE DECISIÓN BAJO INCERTIDUMBRE")
    lines.append("=" * 55)
    lines.append(f"Fecha y hora: {now}\n")

    # Numeración de secciones: secuencial y sin saltos, sin importar cuáles
    # secciones opcionales (combinación generada / diagnóstico por
    # modalidad) terminan mostrándose en esta corrida.
    section_idx = 0

    def next_section(title):
        nonlocal section_idx
        section_idx += 1
        lines.append(f"{NUMBER_EMOJI[section_idx]} {title}")

    # ----------------------------
    # Estado del criterio
    # ----------------------------
    next_section("ESTADO DEL CRITERIO")
    lines.append(f"Estado: {decision_validity.get('status')}")
    lines.append(f"Motivo: {decision_validity.get('reason')}\n")

    # ----------------------------
    # Métricas de estabilidad
    # ----------------------------
    next_section("MÉTRICAS DE ESTABILIDAD")
    lines.append(f"- persistence_mean: {stability_metrics.get('persistence_mean')}")
    lines.append("- window_sensitivity:")
    lines.append(str(stability_metrics.get("window_sensitivity")))
    lines.append(f"- entropy: {stability_metrics.get('entropy')}")
    lines.append(f"- robustness: {stability_metrics.get('robustness')}\n")

    # ----------------------------
    # Combinación generada (solo si hay jugada -- no tiene sentido mostrar
    # "números priorizados" antes de que el lector llegue a la sección que
    # aclara si en realidad hubo abstención)
    # ----------------------------
    if has_selection:
        next_section("COMBINACIÓN GENERADA")
        label = strategy_used or "optimizador de combinación (no el ensamble multi-modelo de ensemble_model.py)"
        top_numbers = ensemble_df["numero"].head(6).tolist()
        lines.append(f"Números generados por: {label}")
        lines.append(", ".join(map(str, top_numbers)) + "\n")

    # ----------------------------
    # Diagnóstico por modalidad (¡NUEVO!)
    # ----------------------------
    if dataset_diagnostics_by_modalidad is not None:
        next_section("DIAGNÓSTICO HISTÓRICO POR MODALIDAD")
        for modalidad, stats in dataset_diagnostics_by_modalidad.items():
            lines.append(f"🔹 {modalidad.title()}")
            lines.append(f"  🔺 Más salidores: {', '.join(map(str, stats['top']))}")
            lines.append(
                f"  🔻 Menos salidores: {', '.join(map(str, stats['bottom']))}"
            )
        lines.append("")

    # ----------------------------
    # Política aplicada
    # ----------------------------
    next_section("POLÍTICA DE DECISIÓN APLICADA")
    lines.append(f"Acción: {exploration_result.get('action')}")
    lines.append(f"Explicación: {exploration_result.get('explanation')}")

    if has_selection:
        lines.append(
            "Selección aplicada: "
            + ", ".join(map(str, exploration_result["selection"]))
        )

    lines.append("")

    # ----------------------------
    # Decisión final
    # ----------------------------
    next_section("DECISIÓN FINAL")
    if has_selection:
        lines.append("Se emite jugada bajo política de exploración controlada.")
    else:
        lines.append("No se emite jugada (abstención racional).")

    lines.append("")

    # ----------------------------
    # Advertencia sobre el azar
    # ----------------------------
    next_section("ADVERTENCIA SOBRE EL AZAR")
    lines.append(
        "Este sistema no predice resultados futuros. "
        "Administra información histórica para construir criterios "
        "bajo incertidumbre. El azar permanece como componente dominante "
        "del proceso."
    )

    return "\n".join(lines)
