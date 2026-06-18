"""
decision_report.py

Genera el informe final del sistema de decisión bajo incertidumbre.
NO justifica resultados.
EXPLICA estados, métricas, políticas y contexto histórico por modalidad.
"""

from datetime import datetime


def generate_decision_report(
    ensemble_df,
    decision_validity,
    exploration_result,
    stability_metrics,
    dataset_diagnostics_by_modalidad=None,  # ← Nuevo parámetro opcional
):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = []

    lines.append("📄 INFORME DE DECISIÓN BAJO INCERTIDUMBRE")
    lines.append("=" * 55)
    lines.append(f"Fecha y hora: {now}\n")

    # ----------------------------
    # 1. Estado del criterio
    # ----------------------------
    lines.append("1️⃣ ESTADO DEL CRITERIO")
    lines.append(f"Estado: {decision_validity.get('status')}")
    lines.append(f"Motivo: {decision_validity.get('reason')}\n")

    # ----------------------------
    # 2. Métricas de estabilidad
    # ----------------------------
    lines.append("2️⃣ MÉTRICAS DE ESTABILIDAD")
    lines.append(f"- persistence_mean: {stability_metrics.get('persistence_mean')}")
    lines.append("- window_sensitivity:")
    lines.append(str(stability_metrics.get("window_sensitivity")))
    lines.append(f"- entropy: {stability_metrics.get('entropy')}")
    lines.append(f"- robustness: {stability_metrics.get('robustness')}\n")

    # ----------------------------
    # 3. Resultado del ensamble
    # ----------------------------
    lines.append("3️⃣ RESULTADO DEL ENSAMBLE")
    top_numbers = ensemble_df["numero"].head(6).tolist()
    lines.append("Números priorizados por el sistema:")
    lines.append(", ".join(map(str, top_numbers)) + "\n")

    # ----------------------------
    # 4. Diagnóstico por modalidad (¡NUEVO!)
    # ----------------------------
    if dataset_diagnostics_by_modalidad is not None:
        lines.append("4️⃣ DIAGNÓSTICO HISTÓRICO POR MODALIDAD")
        for modalidad, stats in dataset_diagnostics_by_modalidad.items():
            lines.append(f"🔹 {modalidad.title()}")
            lines.append(f"  🔺 Más salidores: {', '.join(map(str, stats['top']))}")
            lines.append(
                f"  🔻 Menos salidores: {', '.join(map(str, stats['bottom']))}"
            )
        lines.append("")

    # ----------------------------
    # 5. Política aplicada
    # ----------------------------
    action_idx = 5 if dataset_diagnostics_by_modalidad is not None else 4
    lines.append(f"{action_idx}️⃣ POLÍTICA DE DECISIÓN APLICADA")
    lines.append(f"Acción: {exploration_result.get('action')}")
    lines.append(f"Explicación: {exploration_result.get('explanation')}")

    if exploration_result.get("selection"):
        lines.append(
            "Selección aplicada: "
            + ", ".join(map(str, exploration_result["selection"]))
        )

    lines.append("")

    # ----------------------------
    # 6 o 7. Decisión final
    # ----------------------------
    final_idx = 6 if dataset_diagnostics_by_modalidad is not None else 5
    lines.append(f"{final_idx}️⃣ DECISIÓN FINAL")
    if exploration_result.get("selection"):
        lines.append("Se emite jugada bajo política de exploración controlada.")
    else:
        lines.append("No se emite jugada (abstención racional).")

    lines.append("")

    # ----------------------------
    # Advertencia sobre el azar
    # ----------------------------
    warn_idx = 7 if dataset_diagnostics_by_modalidad is not None else 6
    lines.append(f"{warn_idx}️⃣ ADVERTENCIA SOBRE EL AZAR")
    lines.append(
        "Este sistema no predice resultados futuros. "
        "Administra información histórica para construir criterios "
        "bajo incertidumbre. El azar permanece como componente dominante "
        "del proceso."
    )

    return "\n".join(lines)
