"""
Gestor de tema visual de la aplicación (oscuro / claro + color de acento).

Centraliza la lectura/escritura de las preferencias en el almacenamiento
local (colección `settings`) y la aplicación en caliente del QSS
correspondiente sobre la QApplication activa.

Las hojas de estilo (`dark_theme.qss` / `light_theme.qss`) usan los
tokens `{{ACCENT}}`, `{{ACCENT_HOVER}}` y `{{ACCENT_RGB}}` en vez de
colores fijos para todo lo relacionado al color de acento (botones
primarios, foco de inputs, selección, barra de progreso, etc.). Este
módulo sustituye esos tokens por el color elegido antes de aplicar la
hoja de estilos.
"""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from config import config
from ui.theme.accents import DEFAULT_ACCENT, hex_to_rgb, is_valid_hex_color, lighten

DARK = "dark"
LIGHT = "light"

_settings_repo = None  # se crea perezosamente, tras confirmar que el almacenamiento está listo


def _repo():
    global _settings_repo
    if _settings_repo is None:
        from database.repositories.settings_repository import SettingsRepository

        _settings_repo = SettingsRepository()
    return _settings_repo


# --- Tema oscuro/claro ---


def get_current_theme() -> str:
    try:
        return _repo().get("theme", DARK)
    except Exception:
        return DARK


def _theme_path(theme: str):
    return config.LIGHT_THEME_QSS_PATH if theme == LIGHT else config.THEME_QSS_PATH


def set_theme(theme: str) -> None:
    try:
        _repo().set("theme", theme)
    except Exception:
        pass
    apply_theme(theme)


def toggle_theme() -> str:
    new_theme = LIGHT if get_current_theme() == DARK else DARK
    set_theme(new_theme)
    return new_theme


# --- Color de acento ---


def get_current_accent() -> str:
    try:
        value = _repo().get("accent_color", DEFAULT_ACCENT)
    except Exception:
        value = DEFAULT_ACCENT
    return value if is_valid_hex_color(value) else DEFAULT_ACCENT


def set_accent(hex_color: str) -> None:
    if not is_valid_hex_color(hex_color):
        return
    try:
        _repo().set("accent_color", hex_color)
    except Exception:
        pass
    apply_theme(get_current_theme())


# --- Aplicación de la hoja de estilos ---


def apply_theme(theme: str) -> None:
    """Aplica el QSS del tema elegido, con el color de acento actual ya sustituido."""
    app = QApplication.instance()
    if app is None:
        return
    accent = get_current_accent()
    accent_hover = lighten(accent, 0.18)
    r, g, b = hex_to_rgb(accent)
    try:
        with open(_theme_path(theme), "r", encoding="utf-8") as file:
            qss = file.read()
    except OSError:
        return
    qss = (
        qss.replace("{{ACCENT_HOVER}}", accent_hover)
        .replace("{{ACCENT_RGB}}", f"{r}, {g}, {b}")
        .replace("{{ACCENT}}", accent)
    )
    app.setStyleSheet(qss)
