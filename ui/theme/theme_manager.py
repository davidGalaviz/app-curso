"""
Gestor de tema visual de la aplicación (oscuro / claro).

Centraliza la lectura/escritura de la preferencia en el almacenamiento
local (colección `settings`) y la aplicación en caliente del QSS
correspondiente sobre la QApplication activa.
"""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from config import config

DARK = "dark"
LIGHT = "light"

_settings_repo = None  # se crea perezosamente, tras confirmar que el almacenamiento está listo


def _repo():
    global _settings_repo
    if _settings_repo is None:
        from database.repositories.settings_repository import SettingsRepository

        _settings_repo = SettingsRepository()
    return _settings_repo


def get_current_theme() -> str:
    try:
        return _repo().get("theme", DARK)
    except Exception:
        return DARK


def _theme_path(theme: str):
    return config.LIGHT_THEME_QSS_PATH if theme == LIGHT else config.THEME_QSS_PATH


def apply_theme(theme: str) -> None:
    """Aplica el QSS correspondiente a la QApplication en ejecución."""
    app = QApplication.instance()
    if app is None:
        return
    try:
        with open(_theme_path(theme), "r", encoding="utf-8") as file:
            app.setStyleSheet(file.read())
    except OSError:
        pass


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
