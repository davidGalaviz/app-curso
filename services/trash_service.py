"""
Papelera de reciclaje para secciones, lecciones y quizzes.

Eliminar un elemento desde el Modo Creador no lo borra de inmediato:
lo marca con `deleted_at` (borrado "suave") y deja de aparecer en el
árbol del curso, pero sigue existiendo en el almacenamiento hasta que
el usuario lo restaura o lo purga definitivamente desde esta vista.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from database.repositories.course_repository import CourseRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from database.repositories.section_repository import SectionRepository
from services.course_service import CourseService

NODE_LABELS = {"section": "Sección", "lesson": "Lección", "quiz": "Quiz"}


@dataclass
class TrashEntry:
    node_type: str  # "section" | "lesson" | "quiz"
    item_id: str
    title: str
    course_id: str
    course_title: str
    deleted_at: Optional[datetime]


class TrashService:
    def __init__(self) -> None:
        self.course_repo = CourseRepository()
        self.section_repo = SectionRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.course_service = CourseService()

    def list_trash(self) -> list[TrashEntry]:
        course_titles = {c.id: c.title for c in self.course_repo.get_all()}
        entries: list[TrashEntry] = []

        for section in self.section_repo.find_trashed():
            entries.append(
                TrashEntry(
                    "section", section.id, section.title, section.course_id,
                    course_titles.get(section.course_id, "Curso eliminado"), section.deleted_at,
                )
            )
        for lesson in self.lesson_repo.find_trashed():
            entries.append(
                TrashEntry(
                    "lesson", lesson.id, lesson.title, lesson.course_id,
                    course_titles.get(lesson.course_id, "Curso eliminado"), lesson.deleted_at,
                )
            )
        for quiz in self.quiz_repo.find_trashed():
            entries.append(
                TrashEntry(
                    "quiz", quiz.id, quiz.title, quiz.course_id,
                    course_titles.get(quiz.course_id, "Curso eliminado"), quiz.deleted_at,
                )
            )

        entries.sort(key=lambda e: e.deleted_at or datetime.min, reverse=True)
        return entries

    def _repo_for(self, node_type: str):
        return {"section": self.section_repo, "lesson": self.lesson_repo, "quiz": self.quiz_repo}[node_type]

    def restore(self, node_type: str, item_id: str) -> None:
        if node_type == "section":
            # Restaura también las subsecciones/lecciones/quizzes que se
            # hayan movido a la papelera como parte del mismo borrado en cascada.
            section = self.section_repo.find_by_id(item_id)
            if section is None:
                return
            descendant_ids = self.section_repo.get_descendant_ids(section.course_id, item_id, include_deleted=True)
            for sid in [item_id, *descendant_ids]:
                self.section_repo.restore(sid)
            for lesson in self.lesson_repo.find_trashed({"section_id": {"$in": [item_id, *descendant_ids]}}):
                self.lesson_repo.restore(lesson.id)
            for quiz in self.quiz_repo.find_trashed({"section_id": {"$in": [item_id, *descendant_ids]}}):
                self.quiz_repo.restore(quiz.id)
        else:
            self._repo_for(node_type).restore(item_id)

    def purge(self, node_type: str, item_id: str) -> None:
        if node_type == "section":
            section = self.section_repo.find_by_id(item_id)
            if section is None:
                self.section_repo.delete(item_id)
                return
            self.course_service.delete_section(section.course_id, item_id)
        else:
            self._repo_for(node_type).delete(item_id)

    def empty_trash(self) -> int:
        entries = self.list_trash()
        # Purga primero secciones (que ya se llevan sus hijos en cascada);
        # las lecciones/quizzes cuya sección ya fue purgada simplemente
        # dejan de existir, así que se filtran los que sigan encontrándose.
        count = 0
        for entry in entries:
            if entry.node_type != "section":
                continue
            self.purge(entry.node_type, entry.item_id)
            count += 1
        for entry in self.list_trash():
            self.purge(entry.node_type, entry.item_id)
            count += 1
        return count
