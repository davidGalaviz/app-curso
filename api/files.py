"""
Endpoints de archivos.

Como la app web corre como servidor local en la propia computadora del
usuario, el backend SÍ tiene acceso al sistema de archivos real -- eso
es lo que permite mantener el principio central de la app: nunca
copiar videos/PDFs/imágenes al agregarlos a una lección, solo guardar
su ruta absoluta. `/browse` deja elegir un archivo navegando carpetas
reales (en vez de un `<input type="file">` de navegador, que subiría
una copia del archivo al servidor). `/stream` sirve el archivo
directamente desde esa ruta para reproducirlo/visualizarlo en el
navegador, con soporte de rango de bytes (necesario para que el
`<video>` de HTML pueda buscar/saltar en el video).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from services.media_service import MediaService

router = APIRouter(prefix="/api/files", tags=["files"])

MEDIA_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".webm", ".mov",
    ".pdf",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp",
}


def _home_dir() -> Path:
    return Path.home()


@router.get("/browse")
def browse(path: Optional[str] = Query(default=None)) -> dict:
    """Lista el contenido de una carpeta del sistema (o la carpeta de inicio si no se indica ruta)."""
    target = Path(path) if path else _home_dir()
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail=f"La carpeta no existe: {target}")

    directories = []
    files = []
    try:
        entries = sorted(os.scandir(target), key=lambda e: e.name.lower())
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    for entry in entries:
        if entry.name.startswith("."):
            continue
        try:
            if entry.is_dir():
                directories.append({"name": entry.name, "path": str(Path(entry.path))})
            else:
                suffix = Path(entry.name).suffix.lower()
                files.append(
                    {
                        "name": entry.name,
                        "path": str(Path(entry.path)),
                        "size": entry.stat().st_size,
                        "is_media": suffix in MEDIA_EXTENSIONS,
                    }
                )
        except OSError:
            continue

    parent = str(target.parent) if target.parent != target else None
    return {
        "current_path": str(target),
        "parent_path": parent,
        "directories": directories,
        "files": files,
    }


@router.get("/stream")
def stream(path: str = Query(...)) -> FileResponse:
    """Sirve un archivo (video/PDF/imagen) directamente desde su ruta original, con soporte de Range."""
    if not MediaService.file_exists(path):
        raise HTTPException(status_code=404, detail="Archivo no encontrado en esa ruta")
    return FileResponse(path, filename=Path(path).name, content_disposition_type="inline")


@router.get("/download")
def download(path: str = Query(...), filename: Optional[str] = Query(default=None)) -> FileResponse:
    """Fuerza la descarga (Content-Disposition: attachment) de un archivo por su ruta original."""
    if not MediaService.file_exists(path):
        raise HTTPException(status_code=404, detail="Archivo no encontrado en esa ruta")
    return FileResponse(
        path,
        filename=filename or Path(path).name,
        content_disposition_type="attachment",
    )
