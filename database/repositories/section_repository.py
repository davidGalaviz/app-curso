from __future__ import annotations

from typing import Any, Optional

from bson import ObjectId

from database.repositories.base_repository import BaseRepository
from models.section import Section


class SectionRepository(BaseRepository[Section]):
    collection_name = "sections"

    def _to_model(self, document: dict[str, Any]) -> Section:
        return Section.from_dict(document)

    def _to_document(self, model: Section) -> dict[str, Any]:
        return model.to_dict()

    def get_children(self, course_id: ObjectId, parent_id: Optional[ObjectId]) -> list[Section]:
        return self.find_many(
            {"course_id": course_id, "parent_id": parent_id},
            sort=[("order", 1)],
        )

    def get_all_for_course(self, course_id: ObjectId) -> list[Section]:
        return self.find_many({"course_id": course_id}, sort=[("order", 1)])

    def get_descendant_ids(self, course_id: ObjectId, root_id: ObjectId) -> list[ObjectId]:
        """
        Devuelve recursivamente los ids de todas las subsecciones de
        `root_id`, sin límite de profundidad (útil para borrar en cascada).
        """
        all_sections = self.get_all_for_course(course_id)
        by_parent: dict[Optional[ObjectId], list[Section]] = {}
        for section in all_sections:
            by_parent.setdefault(section.parent_id, []).append(section)

        result: list[ObjectId] = []
        stack = [root_id]
        while stack:
            current = stack.pop()
            for child in by_parent.get(current, []):
                result.append(child.id)
                stack.append(child.id)
        return result

    def next_order(self, course_id: ObjectId, parent_id: Optional[ObjectId]) -> int:
        siblings = self.get_children(course_id, parent_id)
        return (max((s.order for s in siblings), default=-1)) + 1

    def reorder(self, ordered_ids: list[ObjectId]) -> None:
        for index, section_id in enumerate(ordered_ids):
            self.update(section_id, {"order": index})

    def move(self, section_id: ObjectId, new_parent_id: Optional[ObjectId], new_order: int) -> None:
        self.update(section_id, {"parent_id": new_parent_id, "order": new_order})
