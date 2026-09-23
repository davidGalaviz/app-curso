from __future__ import annotations

from typing import Any, Optional

from database.repositories.base_repository import BaseRepository
from models.section import Section


class SectionRepository(BaseRepository[Section]):
    collection_name = "sections"
    supports_trash = True

    def _to_model(self, document: dict[str, Any]) -> Section:
        return Section.from_dict(document)

    def _to_document(self, model: Section) -> dict[str, Any]:
        return model.to_dict()

    def get_children(self, course_id: str, parent_id: Optional[str]) -> list[Section]:
        return self.find_many(
            {"course_id": course_id, "parent_id": parent_id, "deleted_at": None},
            sort=[("order", 1)],
        )

    def get_all_for_course(self, course_id: str) -> list[Section]:
        return self.find_many({"course_id": course_id, "deleted_at": None}, sort=[("order", 1)])

    def get_all_for_course_any(self, course_id: str) -> list[Section]:
        """Igual que `get_all_for_course` pero incluye las que están en la papelera (para purgar en cascada)."""
        return self.find_many({"course_id": course_id}, sort=[("order", 1)])

    def get_descendant_ids(self, course_id: str, root_id: str, include_deleted: bool = False) -> list[str]:
        """
        Devuelve recursivamente los ids de todas las subsecciones de
        `root_id`, sin límite de profundidad (útil para mover a la
        papelera o purgar en cascada).
        """
        all_sections = self.get_all_for_course_any(course_id) if include_deleted else self.get_all_for_course(course_id)
        by_parent: dict[Optional[str], list[Section]] = {}
        for section in all_sections:
            by_parent.setdefault(section.parent_id, []).append(section)

        result: list[str] = []
        stack = [root_id]
        while stack:
            current = stack.pop()
            for child in by_parent.get(current, []):
                result.append(child.id)
                stack.append(child.id)
        return result

    def next_order(self, course_id: str, parent_id: Optional[str]) -> int:
        siblings = self.get_children(course_id, parent_id)
        return (max((s.order for s in siblings), default=-1)) + 1

    def reorder(self, ordered_ids: list[str]) -> None:
        for index, section_id in enumerate(ordered_ids):
            self.update(section_id, {"order": index})

    def move(self, section_id: str, new_parent_id: Optional[str], new_order: int) -> None:
        self.update(section_id, {"parent_id": new_parent_id, "order": new_order})
