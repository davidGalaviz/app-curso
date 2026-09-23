from __future__ import annotations

from typing import Any

from database.repositories.base_repository import BaseRepository
from models.lesson import Lesson


class LessonRepository(BaseRepository[Lesson]):
    collection_name = "lessons"
    supports_trash = True

    def _to_model(self, document: dict[str, Any]) -> Lesson:
        return Lesson.from_dict(document)

    def _to_document(self, model: Lesson) -> dict[str, Any]:
        return model.to_dict()

    def get_by_section(self, section_id: str) -> list[Lesson]:
        return self.find_many({"section_id": section_id, "deleted_at": None}, sort=[("order", 1)])

    def get_by_course(self, course_id: str) -> list[Lesson]:
        return self.find_many({"course_id": course_id, "deleted_at": None}, sort=[("order", 1)])

    def get_by_course_any(self, course_id: str) -> list[Lesson]:
        """Incluye las que están en la papelera (para purgar en cascada)."""
        return self.find_many({"course_id": course_id}, sort=[("order", 1)])

    def delete_by_section_ids(self, section_ids: list[str]) -> None:
        """Borrado permanente (usado al eliminar un curso completo, o al purgar la papelera)."""
        self.collection.delete_many({"section_id": {"$in": section_ids}})

    def soft_delete_by_section_ids(self, section_ids: list[str]) -> None:
        """Mueve a la papelera todas las lecciones de las secciones dadas (borrado en cascada)."""
        for lesson in self.find_many({"section_id": {"$in": section_ids}, "deleted_at": None}):
            self.soft_delete(lesson.id)

    def next_order(self, section_id: str) -> int:
        siblings = self.get_by_section(section_id)
        return (max((l.order for l in siblings), default=-1)) + 1
