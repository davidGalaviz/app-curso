from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path
from typing import Optional

from config import config


class MediaService:
    """
    Servicio responsable de todo lo relacionado con archivos externos.

    Principio central de la app: NUNCA se copian ni mueven archivos.
    Este servicio solo valida rutas, resuelve nombres y delega la
    apertura de adjuntos al sistema operativo.
    """

    @staticmethod
    def file_exists(path: Optional[str]) -> bool:
        if not path:
            return False
        return Path(path).is_file()

    @staticmethod
    def get_filename(path: str) -> str:
        return Path(path).name

    @staticmethod
    def is_video(path: str) -> bool:
        return Path(path).suffix.lower() in config.SUPPORTED_VIDEO_EXTENSIONS

    @staticmethod
    def is_pdf(path: str) -> bool:
        return Path(path).suffix.lower() in config.SUPPORTED_PDF_EXTENSIONS

    @staticmethod
    def is_image(path: str) -> bool:
        return Path(path).suffix.lower() in config.SUPPORTED_IMAGE_EXTENSIONS

    @staticmethod
    def open_with_default_app(path: str) -> None:
        """Abre un archivo adjunto con la aplicación predeterminada del sistema."""
        if not MediaService.file_exists(path):
            raise FileNotFoundError(f"El archivo no existe en la ruta original: {path}")

        system = platform.system()
        if system == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
        elif system == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    @staticmethod
    def build_reference(path: str) -> dict:
        """
        Construye el diccionario mínimo que se guarda en el archivo JSON para
        cualquier recurso: solo ruta absoluta y nombre de archivo.
        """
        return {
            "path": str(Path(path)),
            "filename": Path(path).name,
        }
