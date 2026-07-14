"""
Configuración global de la aplicación.

Toda constante de conexión, rutas de recursos y parámetros generales
vive aquí para evitar "magic strings" repartidos por el proyecto.
"""

from __future__ import annotations

import os
from pathlib import Path


class Config:
    # --- Almacenamiento local (JSON) ---
    # Cada colección (courses, sections, lessons, quizzes, progress,
    # settings) se guarda como un archivo .json independiente dentro
    # de este directorio. Se puede sobreescribir con la variable de
    # entorno LMS_DATA_DIR (por ejemplo, para apuntar a una carpeta
    # sincronizada en la nube).
    BASE_DIR: Path = Path(__file__).resolve().parent
    DATA_DIR: Path = Path(os.environ.get("LMS_DATA_DIR", str(BASE_DIR / "data")))

    # --- Rutas ---
    RESOURCES_DIR: Path = BASE_DIR / "resources"
    THEME_QSS_PATH: Path = BASE_DIR / "ui" / "theme" / "dark_theme.qss"
    LIGHT_THEME_QSS_PATH: Path = BASE_DIR / "ui" / "theme" / "light_theme.qss"

    # --- App ---
    APP_NAME: str = "Personal LMS"
    APP_ORG: str = "PersonalLMS"
    APP_VERSION: str = "0.1.0"

    # --- UI ---
    SIDEBAR_WIDTH: int = 260
    CARD_MIN_WIDTH: int = 260
    CARD_MIN_HEIGHT: int = 220

    # --- Progreso / metas ---
    DEFAULT_DAILY_GOAL_MINUTES: int = 30

    # --- Video ---
    SUPPORTED_VIDEO_EXTENSIONS = (".mp4", ".mkv", ".avi", ".webm")
    SUPPORTED_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")
    SUPPORTED_PDF_EXTENSIONS = (".pdf",)


config = Config()
