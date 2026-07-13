from __future__ import annotations

from typing import Any, Optional

from bson import ObjectId

from database.repositories.base_repository import BaseRepository
from models.course import Course


class CourseRepository(BaseRepository[Course]):
    collection_name = "courses"

    def _to_model(self, document: dict[str, Any]) -> Course:
        return Course.from_dict(document)

    def _to_document(self, model: Course) -> dict[str, Any]:
        return model.to_dict()

    def get_all(self) -> list[Course]:
        return self.find_many({}, sort=[("updated_at", -1)])

    def get_by_id(self, course_id: ObjectId) -> Optional[Course]:
        return self.find_by_id(course_id)

    def get_in_progress(self, limit: int = 5) -> list[Course]:
        cursor = self.collection.find({"status": "in_progress"}).sort("updated_at", -1).limit(limit)
        return [self._to_model(doc) for doc in cursor]

    def get_completed(self) -> list[Course]:
        return self.find_many({"status": "completed"}, sort=[("updated_at", -1)])

    def get_recent(self, limit: int = 6) -> list[Course]:
        cursor = self.collection.find({}).sort("updated_at", -1).limit(limit)
        return [self._to_model(doc) for doc in cursor]

    def update_progress_percent(self, course_id: ObjectId, percent: float) -> None:
        status = "not_started"
        if percent >= 100:
            status = "completed"
        elif percent > 0:
            status = "in_progress"
        self.update(course_id, {"progress_percent": percent, "status": status})

    def search(self, text: str) -> list[Course]:
        query = {"title": {"$regex": text, "$options": "i"}} if text else {}
        return self.find_many(query, sort=[("title", 1)])
