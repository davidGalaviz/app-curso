"""
Exporta un curso completo, una sola sección o una lección suelta --
estructura, lecciones (con sus bloques), quizzes y los archivos
multimedia que referencian -- a una carpeta autocontenida, lista para
compartirse, respaldarse o importarse en otra instalación de la app.
Opcionalmente comprime el resultado en un único archivo `.zip`.

Los archivos multimedia (video, PDF, imagen, adjuntos) se copian con
nombres cortos aleatorios dentro de una subcarpeta `media/`, en vez de
conservar sus rutas/nombres originales -- esto evita rutas larguísimas
o con caracteres problemáticos al mover el paquete entre carpetas o
computadoras. El curso original en esta computadora nunca se modifica,
mueve ni se le renombran sus archivos: solo se copian.

`preflight()` hace una verificación de integridad ANTES de copiar
nada: cuenta cuántos archivos existen realmente, su tamaño total, y
cuáles ya no se encuentran en su ruta original (para avisar de
antemano en vez de descubrirlo a mitad de la copia).
"""

from __future__ import annotations

import copy
import re
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from database.json_store import write_json_file
from database.repositories.course_repository import CourseRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from database.repositories.section_repository import SectionRepository
from models.course import Course
from models.lesson import Lesson
from models.quiz import Quiz
from models.section import Section
from services.media_service import MediaService

MANIFEST_FILENAME = "manifest.json"
MEDIA_DIRNAME = "media"
MANIFEST_VERSION = 1

# Tipos de bloque que referencian un archivo externo vía `data.path`.
FILE_BLOCK_TYPES = {"video", "pdf", "image", "file"}

ProgressCallback = Callable[[int, int, str], None]


@dataclass
class ExportResult:
    output_path: Path
    title: str
    media_files_copied: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class PreflightResult:
    scope: str
    title: str
    section_count: int
    lesson_count: int
    quiz_count: int
    existing_files: list[Path]
    existing_size_bytes: int
    missing_files: list[str]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "curso"


class CourseExportService:
    """Construye paquetes de exportación (curso, sección o lección) con progreso reportable."""

    def __init__(self) -> None:
        self.course_repo = CourseRepository()
        self.section_repo = SectionRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()

    # --- Recolección de datos según el alcance ---

    def _gather(
        self, scope: str, target_id: str
    ) -> tuple[Optional[Course], list[Section], list[Lesson], list[Quiz], str]:
        if scope == "course":
            course = self.course_repo.find_by_id(target_id)
            if course is None:
                raise ValueError("Curso no encontrado")
            sections = self.section_repo.get_all_for_course(target_id)
            lessons = self.lesson_repo.get_by_course(target_id)
            quizzes = self.quiz_repo.get_by_course(target_id)
            return course, sections, lessons, quizzes, course.title

        if scope == "section":
            section = self.section_repo.find_by_id(target_id)
            if section is None:
                raise ValueError("Sección no encontrada")
            course = self.course_repo.find_by_id(section.course_id)
            descendant_ids = self.section_repo.get_descendant_ids(section.course_id, target_id)
            all_section_ids = [target_id, *descendant_ids]
            sections = [section] + [
                s for s in self.section_repo.get_all_for_course(section.course_id) if s.id in descendant_ids
            ]
            lessons = self.lesson_repo.find_many({"section_id": {"$in": all_section_ids}, "deleted_at": None})
            quizzes = self.quiz_repo.find_many({"section_id": {"$in": all_section_ids}, "deleted_at": None})
            return course, sections, lessons, quizzes, section.title

        if scope == "lesson":
            lesson = self.lesson_repo.find_by_id(target_id)
            if lesson is None:
                raise ValueError("Lección no encontrada")
            course = self.course_repo.find_by_id(lesson.course_id)
            return course, [], [lesson], [], lesson.title

        raise ValueError(f"Alcance de exportación desconocido: {scope}")

    @staticmethod
    def _unique_file_paths(lessons: list[Lesson]) -> list[str]:
        seen: list[str] = []
        seen_set: set[str] = set()
        for lesson in lessons:
            for block in lesson.blocks:
                if block.type.value not in FILE_BLOCK_TYPES:
                    continue
                path = block.data.get("path")
                if path and path not in seen_set:
                    seen_set.add(path)
                    seen.append(path)
        return seen

    # --- Verificación de integridad previa ---

    def preflight(self, scope: str, target_id: str) -> PreflightResult:
        _course, sections, lessons, _quizzes, title = self._gather(scope, target_id)
        quizzes = _quizzes
        file_paths = self._unique_file_paths(lessons)

        existing_files: list[Path] = []
        missing_files: list[str] = []
        for path in file_paths:
            if MediaService.file_exists(path):
                existing_files.append(Path(path))
            else:
                missing_files.append(path)

        total_size = 0
        for file_path in existing_files:
            try:
                total_size += file_path.stat().st_size
            except OSError:
                pass

        return PreflightResult(
            scope=scope,
            title=title,
            section_count=len(sections),
            lesson_count=len(lessons),
            quiz_count=len(quizzes),
            existing_files=existing_files,
            existing_size_bytes=total_size,
            missing_files=missing_files,
        )

    # --- Exportación ---

    def export(
        self,
        scope: str,
        target_id: str,
        destination_dir: Path,
        as_zip: bool = True,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> ExportResult:
        course, sections, lessons, quizzes, title = self._gather(scope, target_id)
        if course is None:
            raise ValueError("No se encontró el curso al que pertenece este contenido")

        file_paths = self._unique_file_paths(lessons)
        total_steps = len(file_paths) + 1 + (1 if as_zip else 0)  # + manifiesto (+ compresión)
        completed_steps = 0

        def report(message: str) -> None:
            if progress_callback:
                progress_callback(completed_steps, total_steps, message)

        report("Preparando exportación…")

        package_dir = self._ensure_unique_dir(Path(destination_dir) / _slugify(title))
        media_dir = package_dir / MEDIA_DIRNAME
        media_dir.mkdir(parents=True, exist_ok=True)

        warnings: list[str] = []
        path_token_map: dict[str, str] = {}

        lesson_dicts = []
        for lesson in lessons:
            lesson_dict = copy.deepcopy(lesson.to_dict())
            for block in lesson_dict.get("blocks", []):
                if block.get("type") in FILE_BLOCK_TYPES:
                    status = self._export_block_file(block, media_dir, path_token_map, warnings)
                    if status == "copied":
                        completed_steps += 1
                        filename = (block.get("data") or {}).get("filename") or "archivo"
                        report(f"Copiando {filename}…")
            lesson_dicts.append(lesson_dict)

        manifest = {
            "app": "personal_lms",
            "manifest_version": MANIFEST_VERSION,
            "scope": scope,
            "course": course.to_dict(),
            "sections": [s.to_dict() for s in sections],
            "lessons": lesson_dicts,
            "quizzes": [q.to_dict() for q in quizzes],
        }
        write_json_file(package_dir / MANIFEST_FILENAME, manifest)
        completed_steps += 1
        report("Escribiendo manifiesto…")

        output_path = package_dir
        if as_zip:
            zip_path_str = shutil.make_archive(str(package_dir), "zip", root_dir=package_dir)
            shutil.rmtree(package_dir)
            output_path = Path(zip_path_str)
            completed_steps += 1
            report("Comprimiendo paquete…")

        report("Exportación completa")

        return ExportResult(
            output_path=output_path,
            title=title,
            media_files_copied=len(path_token_map),
            warnings=warnings,
        )

    # --- Compatibilidad con el nombre anterior (exporta un curso completo) ---

    def export_course(
        self,
        course_id: str,
        destination_dir: Path,
        as_zip: bool = True,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> ExportResult:
        return self.export("course", course_id, destination_dir, as_zip, progress_callback)

    @staticmethod
    def _export_block_file(block: dict, media_dir: Path, path_token_map: dict[str, str], warnings: list[str]) -> str:
        """Devuelve 'copied', 'reused' (ya se había copiado ese mismo archivo) o 'missing'."""
        data = block.get("data") or {}
        source_path = data.get("path")
        if not source_path:
            return "skip"

        if not MediaService.file_exists(source_path):
            warnings.append(f"Archivo no encontrado, se omitió del paquete: {source_path}")
            data["path"] = None
            data["export_missing"] = True
            return "missing"

        if source_path in path_token_map:
            data["path"] = f"{MEDIA_DIRNAME}/{path_token_map[source_path]}"
            return "reused"

        suffix = Path(source_path).suffix
        token = uuid.uuid4().hex[:12]
        relative_name = f"{token}{suffix}"
        shutil.copy2(source_path, media_dir / relative_name)
        path_token_map[source_path] = relative_name
        data["path"] = f"{MEDIA_DIRNAME}/{relative_name}"
        return "copied"

    @staticmethod
    def _ensure_unique_dir(path: Path) -> Path:
        if not path.exists():
            return path
        counter = 2
        while True:
            candidate = path.parent / f"{path.name}-{counter}"
            if not candidate.exists():
                return candidate
            counter += 1
