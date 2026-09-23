"""
Importa un paquete exportado con `CourseExportService` (carpeta o
archivo `.zip`). Según el `scope` guardado en su manifiesto:

- "course":  crea un curso completamente nuevo.
- "section": inserta la(s) sección(es) del paquete como sección(es)
             raíz de un curso EXISTENTE que el usuario elige.
- "lesson":  inserta la lección dentro de una sección nueva llamada
             "Importado" en un curso EXISTENTE que el usuario elige.

En todos los casos se generan IDs nuevos (sin colisionar con nada
existente) y los archivos multimedia empaquetados se copian a una
carpeta permanente dentro de los datos de la app
(`config.DATA_DIR/imported_media/<course_id>/`), reescribiendo las
rutas de los bloques para que apunten ahí.
"""

from __future__ import annotations

import shutil
import tempfile
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from config import config
from database.json_store import read_json_file
from database.repositories.course_repository import CourseRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from database.repositories.section_repository import SectionRepository
from models.course import Course, CourseStatus
from models.lesson import Lesson
from models.quiz import Quiz
from models.section import Section
from services.course_export_service import FILE_BLOCK_TYPES, MANIFEST_FILENAME, MEDIA_DIRNAME

ProgressCallback = Callable[[int, int, str], None]


@dataclass
class PackagePreview:
    scope: str
    title: str
    section_count: int
    lesson_count: int
    quiz_count: int
    media_count: int


@dataclass
class ImportResult:
    course_id: str
    course_title: str
    scope: str
    warnings: list[str] = field(default_factory=list)


class CourseImportError(RuntimeError):
    pass


class CourseImportService:
    def __init__(self) -> None:
        self.course_repo = CourseRepository()
        self.section_repo = SectionRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()

    # --- Lectura del paquete ---

    def _open_package(self, source_path: Path) -> tuple[Path, Optional[tempfile.TemporaryDirectory]]:
        source_path = Path(source_path)
        if source_path.is_file() and source_path.suffix.lower() == ".zip":
            temp_dir = tempfile.TemporaryDirectory(prefix="lms_import_")
            with zipfile.ZipFile(source_path) as archive:
                archive.extractall(temp_dir.name)
            return Path(temp_dir.name), temp_dir
        if source_path.is_dir():
            return source_path, None
        raise CourseImportError("La ruta debe ser una carpeta exportada o un archivo .zip válido.")

    def _locate_manifest(self, package_dir: Path) -> Path:
        manifest_path = package_dir / MANIFEST_FILENAME
        if manifest_path.exists():
            return manifest_path
        candidates = list(package_dir.glob(f"*/{MANIFEST_FILENAME}"))
        if not candidates:
            raise CourseImportError(f"No se encontró '{MANIFEST_FILENAME}' en el paquete seleccionado.")
        return candidates[0]

    def preview(self, source_path: Path) -> PackagePreview:
        """Lee el manifiesto sin importar nada, para saber qué contiene el paquete de antemano."""
        package_dir, temp_dir = self._open_package(source_path)
        try:
            manifest_path = self._locate_manifest(package_dir)
            manifest = read_json_file(manifest_path)
            scope = manifest.get("scope", "course")
            title = manifest.get("course", {}).get("title", "Curso")
            if scope == "section" and manifest.get("sections"):
                title = manifest["sections"][0].get("title", title)
            elif scope == "lesson" and manifest.get("lessons"):
                title = manifest["lessons"][0].get("title", title)
            media_dir = manifest_path.parent / MEDIA_DIRNAME
            media_count = len(list(media_dir.iterdir())) if media_dir.is_dir() else 0
            return PackagePreview(
                scope=scope,
                title=title,
                section_count=len(manifest.get("sections", [])),
                lesson_count=len(manifest.get("lessons", [])),
                quiz_count=len(manifest.get("quizzes", [])),
                media_count=media_count,
            )
        finally:
            if temp_dir is not None:
                temp_dir.cleanup()

    # --- Importación ---

    def import_course(
        self,
        source_path: Path,
        target_course_id: Optional[str] = None,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> ImportResult:
        package_dir, temp_dir = self._open_package(source_path)
        try:
            manifest_path = self._locate_manifest(package_dir)
            manifest = read_json_file(manifest_path)
            return self._import_from_manifest(manifest, manifest_path.parent, target_course_id, progress_callback)
        finally:
            if temp_dir is not None:
                temp_dir.cleanup()

    def _import_from_manifest(
        self,
        manifest: dict,
        package_dir: Path,
        target_course_id: Optional[str],
        progress_callback: Optional[ProgressCallback],
    ) -> ImportResult:
        scope = manifest.get("scope", "course")
        warnings: list[str] = []
        id_map: dict[str, str] = {}

        def mapped_id(old_id: Optional[str]) -> Optional[str]:
            if not old_id:
                return None
            if old_id not in id_map:
                id_map[old_id] = uuid.uuid4().hex
            return id_map[old_id]

        media_source_dir = package_dir / MEDIA_DIRNAME
        media_file_count = len(list(media_source_dir.iterdir())) if media_source_dir.is_dir() else 0
        total_steps = media_file_count + 2  # copiar medios + crear estructura + finalizar
        completed_steps = 0

        def report(message: str) -> None:
            if progress_callback:
                progress_callback(completed_steps, total_steps, message)

        report("Leyendo paquete…")

        if scope == "course":
            course_data = manifest.get("course", {})
            course = Course.from_dict(course_data)
            course.id = mapped_id(course_data.get("_id")) or uuid.uuid4().hex
            course.progress_percent = 0.0
            course.status = CourseStatus.NOT_STARTED
            self.course_repo.insert(course)
            new_course_id = course.id
            course_title = course.title
            default_parent_id = None
        else:
            if not target_course_id:
                raise CourseImportError("Este paquete requiere elegir un curso destino para importarlo.")
            target_course = self.course_repo.find_by_id(target_course_id)
            if target_course is None:
                raise CourseImportError("El curso destino ya no existe.")
            new_course_id = target_course_id
            course_title = target_course.title
            default_parent_id = None
            if scope == "lesson":
                # Las lecciones sueltas se agrupan en una sección nueva para no
                # quedar "flotando" sin ningún contenedor visible en el árbol.
                holder_order = self.section_repo.next_order(new_course_id, None)
                holder = Section(course_id=new_course_id, title="Importado", parent_id=None, order=holder_order)
                default_parent_id = self.section_repo.insert(holder)

        completed_steps += 1
        report("Copiando archivos multimedia…")

        media_dest_dir = config.DATA_DIR / "imported_media" / new_course_id
        if media_source_dir.is_dir():
            media_dest_dir.mkdir(parents=True, exist_ok=True)
            for item in media_source_dir.iterdir():
                if item.is_file():
                    shutil.copy2(item, media_dest_dir / item.name)
                    completed_steps += 1
                    report(f"Copiando {item.name}…")

        is_first_section = True
        for section_data in manifest.get("sections", []):
            section = Section.from_dict(section_data)
            section.id = mapped_id(section_data.get("_id"))
            section.course_id = new_course_id
            parent_old_id = section_data.get("parent_id")
            if scope == "section" and is_first_section:
                # La sección raíz del paquete pierde su padre original (que no
                # forma parte de este paquete) y se vuelve raíz en el destino.
                section.parent_id = None
            else:
                section.parent_id = mapped_id(parent_old_id) if parent_old_id else None
            is_first_section = False
            self.section_repo.insert(section)

        for lesson_data in manifest.get("lessons", []):
            lesson = Lesson.from_dict(lesson_data)
            lesson.id = mapped_id(lesson_data.get("_id"))
            lesson.course_id = new_course_id
            if scope == "lesson":
                # No hay secciones en un paquete de lección suelta: se agrupan
                # en la sección "Importado" creada arriba en el curso destino.
                lesson.section_id = default_parent_id
            else:
                lesson.section_id = mapped_id(lesson_data.get("section_id"))
            for block in lesson.blocks:
                if block.type.value in FILE_BLOCK_TYPES:
                    self._resolve_block_path(block, media_dest_dir, warnings)
            self.lesson_repo.insert(lesson)

        for quiz_data in manifest.get("quizzes", []):
            quiz = Quiz.from_dict(quiz_data)
            quiz.id = mapped_id(quiz_data.get("_id"))
            quiz.course_id = new_course_id
            if scope == "lesson":
                quiz.section_id = default_parent_id
            else:
                quiz.section_id = mapped_id(quiz_data.get("section_id"))
            self.quiz_repo.insert(quiz)

        completed_steps = total_steps
        report("Importación completa")

        return ImportResult(course_id=new_course_id, course_title=course_title, scope=scope, warnings=warnings)

    @staticmethod
    def _resolve_block_path(block, media_dest_dir: Path, warnings: list[str]) -> None:
        relative_path = block.data.get("path")
        if not relative_path:
            return
        filename = Path(relative_path).name
        resolved = media_dest_dir / filename
        if resolved.exists():
            block.data["path"] = str(resolved)
        else:
            warnings.append(f"Archivo multimedia faltante en el paquete: {block.data.get('filename', filename)}")
            block.data["path"] = None
