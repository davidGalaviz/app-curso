"""
Preferencia de modo de estudio: cómo se muestra un curso al
consumirlo. Se guarda en el almacenamiento local (colección
`settings`, clave `study_view_mode`) y aplica a todos los cursos.
"""

from __future__ import annotations

CARDS = "cards"
ARTICLE = "article"
BLOCKS = "blocks"

DEFAULT_MODE = BLOCKS

MODE_LABELS = {
    CARDS: "🗂️  Tarjetas",
    ARTICLE: "📄  Artículo",
    BLOCKS: "🧱  Bloques",
}

_settings_repo = None


def _repo():
    global _settings_repo
    if _settings_repo is None:
        from database.repositories.settings_repository import SettingsRepository

        _settings_repo = SettingsRepository()
    return _settings_repo


def get_mode() -> str:
    try:
        value = _repo().get("study_view_mode", DEFAULT_MODE)
    except Exception:
        value = DEFAULT_MODE
    return value if value in MODE_LABELS else DEFAULT_MODE


def set_mode(mode: str) -> None:
    if mode not in MODE_LABELS:
        return
    try:
        _repo().set("study_view_mode", mode)
    except Exception:
        pass
