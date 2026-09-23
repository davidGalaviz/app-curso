from __future__ import annotations

from fastapi import APIRouter, Body

from database.repositories.settings_repository import SettingsRepository
from services.progress_service import ProgressService
from theme.accents import ACCENT_PRESETS, DEFAULT_ACCENT, is_valid_hex_color

router = APIRouter(prefix="/api/settings", tags=["settings"])
settings_repo = SettingsRepository()
progress_service = ProgressService()

DARK = "dark"
LIGHT = "light"


@router.get("")
def get_settings() -> dict:
    return {
        "theme": settings_repo.get("theme", DARK),
        "accent_color": settings_repo.get("accent_color", DEFAULT_ACCENT),
        "study_view_mode": settings_repo.get("study_view_mode", "blocks"),
        "daily_goal_minutes": progress_service.get_daily_goal_minutes(),
        "accent_presets": [{"id": pid, "name": name, "color": color} for pid, name, color in ACCENT_PRESETS],
    }


@router.put("/theme")
def set_theme(payload: dict = Body(...)) -> dict:
    theme = payload.get("theme")
    if theme not in (DARK, LIGHT):
        theme = DARK
    settings_repo.set("theme", theme)
    return {"theme": theme}


@router.put("/accent")
def set_accent(payload: dict = Body(...)) -> dict:
    color = payload.get("accent_color", DEFAULT_ACCENT)
    if not is_valid_hex_color(color):
        color = DEFAULT_ACCENT
    settings_repo.set("accent_color", color)
    return {"accent_color": color}


@router.put("/study-mode")
def set_study_mode(payload: dict = Body(...)) -> dict:
    mode = payload.get("study_view_mode", "blocks")
    if mode not in ("cards", "article", "blocks"):
        mode = "blocks"
    settings_repo.set("study_view_mode", mode)
    return {"study_view_mode": mode}


@router.put("/daily-goal")
def set_daily_goal(payload: dict = Body(...)) -> dict:
    minutes = int(payload.get("daily_goal_minutes", 30))
    progress_service.set_daily_goal_minutes(minutes)
    return {"daily_goal_minutes": minutes}
