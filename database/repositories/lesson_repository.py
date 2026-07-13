from __future__ import annotations

from typing import Any

from bson import ObjectId

from database.repositories.base_repository import BaseRepository
from models.lesson import Lesson


class LessonRepository(BaseRepository[Lesson]):
    collection_name = "lessons"

    def _to_model(self, document: dict[str, Any]) -> Lesson:
        return Lesson.from_dict(document)

    def _to_document(self, model: Lesson) -> dict[str, Any]:
        return model.to_dict()

    def get_by_section(self, section_id: ObjectId) -> list[Lesson]:
        return self.find_many({"section_id": section_id}, sort=[("order", 1)])

    def get_by_course(self, course_id: ObjectId) -> list[Lesson]:
        return self.find_many({"course_id": course_id}, sort=[("order", 1)])

    def delete_by_section_ids(self, section_ids: list[ObjectId]) -> None:
        self.collection.delete_many({"section_id": {"$in": section_ids}})

    def next_order(self, section_id: ObjectId) -> int:
        siblings = self.get_by_section(section_id)
        return (max((l.order for l in siblings), default=-1)) + 1
