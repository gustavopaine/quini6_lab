"""
CONFIGURACIÓN CENTRAL DEL SISTEMA
=================================

Este módulo define los parámetros doctrinarios del sistema de decisión
bajo incertidumbre. No contiene lógica operativa ni dependencias pesadas.

Su función es:
- Unificar criterios
- Asegurar coherencia epistemológica
- Facilitar auditoría y ajustes controlados
"""

# ============================================================
# 🔢 PARÁMETROS GENERALES DEL SISTEMA
# ============================================================

RANDOM_SEED = 42
MAX_NUMBERS = 6

# ============================================================
# 📐 CRITERIOS DE ESTABILIDAD
# ============================================================

# Umbral mínimo aceptable de similitud (Jaccard)
MIN_JACCARD = 0.85

# Umbral mínimo de robustez global
MIN_ROBUSTNESS = 0.80

# Entropía máxima tolerada (mayor = más azar)
MAX_ENTROPY = 4.0

# Ventanas utilizadas para sensibilidad temporal
STABILITY_WINDOWS = [30, 50, 100]

# ============================================================
# 🧠 CRITERIOS DE VALIDEZ DE DECISIÓN
# ============================================================

# Estados posibles del criterio
CRITERION_VALID = "VALID"
CRITERION_INVALID = "INVALID"
CRITERION_UNCERTAIN = "UNCERTAIN"

# ============================================================
# 🎲 POLÍTICA DE DECISIÓN
# ============================================================

POLICY_PLAY = "PLAY"
POLICY_ABSTAIN = "ABSTAIN"
POLICY_EXPLORE = "EXPLORE"

# ============================================================
# 🤖 PARÁMETROS DEL MODELO ML (abstractos)
# ============================================================

# Estos valores no asumen un modelo específico
ML_CONFIDENCE_THRESHOLD = 0.60
ML_MIN_SIGNAL_STRENGTH = 0.55

# ============================================================
# 📊 ENSAMBLE
# ============================================================

ENSEMBLE_WEIGHTS = {
    "frequency": 0.4,
    "ml": 0.4,
    "probabilistic": 0.2,
}

# ============================================================
# 📄 REPORTE
# ============================================================

REPORT_TITLE = "INFORME DE DECISIÓN BAJO INCERTIDUMBRE"
REPORT_WARNING = (
    "Este sistema no predice resultados futuros. "
    "Administra información histórica para construir "
    "criterios bajo incertidumbre. "
    "El azar permanece como componente dominante del proceso."
)

# ============================================================
# 🛑 SEGURIDAD
# ============================================================

# Si algo falla en la evaluación, el sistema debe abstenerse
FAILSAFE_POLICY = POLICY_ABSTAIN
