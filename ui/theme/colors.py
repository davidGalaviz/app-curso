"""
Paleta de colores centralizada, inspirada en Linear / Notion / Discord
en modo oscuro. Usar siempre estas constantes en vez de strings hex
sueltos en el código de widgets, para mantener consistencia visual.
"""

BG_PRIMARY = "#0f1115"
BG_SECONDARY = "#161922"
BG_TERTIARY = "#1d212c"
BG_ELEVATED = "#232733"
BG_HOVER = "#282d3a"

BORDER = "#2a2f3d"
BORDER_SUBTLE = "#20242f"

TEXT_PRIMARY = "#e6e8ef"
TEXT_SECONDARY = "#9298a9"
TEXT_MUTED = "#6b7182"

ACCENT = "#7c6cf6"
ACCENT_HOVER = "#8f81f8"
ACCENT_MUTED = "#3a3560"

SUCCESS = "#3ecf8e"
WARNING = "#f5b544"
DANGER = "#f2545b"
INFO = "#4ea8de"

CARD_GRADIENT_START = "#1c2030"
CARD_GRADIENT_END = "#161922"

LEVEL_COLORS = {
    "beginner": SUCCESS,
    "intermediate": WARNING,
    "advanced": DANGER,
}

STATUS_COLORS = {
    "not_started": TEXT_MUTED,
    "in_progress": INFO,
    "completed": SUCCESS,
}
