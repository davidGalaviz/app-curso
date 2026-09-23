"""
Personal LMS -- versión web.

Ejecutar con:  python main.py
Luego abrir:   http://127.0.0.1:8000

Esta es una app de escritorio disfrazada de app web: el servidor corre
en la propia computadora del usuario (no en la nube), así que sigue
teniendo acceso directo al sistema de archivos real -- por eso puede
seguir cumpliendo el principio de "nunca copiar videos/PDFs, solo
referenciar su ruta". Los datos se guardan igual que antes, en
archivos JSON locales (ver `config.py`).
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api import courses, files, import_router, lessons, progress, quizzes, sections, settings, stats, trash
from config import config

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title=config.APP_NAME)

app.include_router(courses.router)
app.include_router(sections.router)
app.include_router(lessons.router)
app.include_router(quizzes.router)
app.include_router(progress.router)
app.include_router(settings.router)
app.include_router(stats.router)
app.include_router(trash.router)
app.include_router(files.router)
app.include_router(import_router.router)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
