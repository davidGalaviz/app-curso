"""
Configuración global de la aplicación.

Toda constante de conexión, rutas de recursos y parámetros generales
vive aquí para evitar "magic strings" repartidos por el proyecto.
"""

from __future__ import annotations

import os
from pathlib import Path


class Config:
    # --- MongoDB ---
    MONGO_URI: str = os.environ.get("LMS_MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME: str = os.environ.get("LMS_MONGO_DB", "personal_lms")

    # --- Rutas ---
    BASE_DIR: Path = Path(__file__).resolve().parent
    RESOURCES_DIR: Path = BASE_DIR / "resources"
    THEME_QSS_PATH: Path = BASE_DIR / "ui" / "theme" / "dark_theme.qss"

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
