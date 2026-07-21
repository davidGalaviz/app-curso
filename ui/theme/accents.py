"""
Paleta de colores de acento seleccionables desde Configuración.

Cada preset define un color base; el color de "hover" y las variantes
translúcidas usadas en la hoja de estilos se derivan automáticamente
con las utilidades de este módulo (ver `ui.theme.theme_manager`).
"""

from __future__ import annotations

DEFAULT_ACCENT = "#7c6cf6"

# (id, nombre visible, color base)
ACCENT_PRESETS: list[tuple[str, str, str]] = [
    ("blue", "Azul", "#2f6fed"),
    ("slate_blue", "Gris azulado", "#64748b"),
    ("sky", "Celeste", "#38a3f5"),
    ("indigo", "Índigo", "#5b5bd6"),
    ("teal", "Verde azulado", "#14b8a6"),
    ("mint", "Menta", "#10b981"),
    ("green", "Verde", "#22a55e"),
    ("sage", "Salvia", "#7a9d4e"),
    ("yellow", "Amarillo", "#ca8a04"),
    ("orange", "Naranja", "#ea7317"),
    ("terracotta", "Terracota", "#c2603c"),
    ("brown", "Café", "#8a5a44"),
    ("rose", "Rosa", "#d6486e"),
    ("magenta", "Magenta", "#b23a8f"),
    ("lavender", "Lavanda", "#8b6fd6"),
    ("purple", "Morado", "#7c3aed"),
]

DEFAULT_ACCENT_ID = "purple_default"


def preset_by_id(preset_id: str) -> tuple[str, str, str] | None:
    for entry in ACCENT_PRESETS:
        if entry[0] == preset_id:
            return entry
    return None


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(ch * 2 for ch in hex_color)
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def lighten(hex_color: str, amount: float) -> str:
    """Mezcla el color con blanco. `amount` entre 0 (sin cambio) y 1 (blanco puro)."""
    r, g, b = hex_to_rgb(hex_color)
    r = round(r + (255 - r) * amount)
    g = round(g + (255 - g) * amount)
    b = round(b + (255 - b) * amount)
    return f"#{r:02x}{g:02x}{b:02x}"


def is_valid_hex_color(value: str) -> bool:
    if not value.startswith("#") or len(value) not in (4, 7):
        return False
    try:
        hex_to_rgb(value)
        return True
    except ValueError:
        return False
