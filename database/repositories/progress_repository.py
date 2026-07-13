from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from bson import ObjectId

from database.repositories.base_repository import BaseRepository
from models.progress import Progress


class ProgressRepository(BaseRepository[Progress]):
    collection_name = "progress"

    def _to_model(self, document: dict[str, Any]) -> Progress:
        return Progress.from_dict(document)

    def _to_document(self, model: Progress) -> dict[str, Any]:
        return model.to_dict()

    def get_for_item(self, course_id: ObjectId, item_id: ObjectId) -> Optional[Progress]:
        document = self.collection.find_one({"course_id": course_id, "item_id": item_id})
        return self._to_model(document) if document else None

    def upsert(self, progress: Progress) -> None:
        """Crea o actualiza el progreso de un item (lección/quiz)."""
        progress.last_accessed = datetime.now(timezone.utc)
        document = progress.to_dict()
        document.pop("_id", None)
        self.collection.update_one(
            {"course_id": progress.course_id, "item_id": progress.item_id},
            {"$set": document},
            upsert=True,
        )

    def get_all_for_course(self, course_id: ObjectId) -> list[Progress]:
        return self.find_many({"course_id": course_id})

    def get_time_spent_today_seconds(self, course_ids: Optional[list[ObjectId]] = None) -> float:
        """
        Suma aproximada de tiempo estudiado 'hoy', basada en los
        registros cuyo last_accessed cae en la fecha actual (UTC).
        """
        today = datetime.now(timezone.utc).date()
        start = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
        query: dict[str, Any] = {"last_accessed": {"$gte": start}}
        if course_ids:
            query["course_id"] = {"$in": course_ids}
        total = 0.0
        for doc in self.collection.find(query):
            total += doc.get("time_spent_seconds", 0.0)
        return total

    def get_continue_item(self, course_id: ObjectId) -> Optional[Progress]:
        document = self.collection.find_one(
            {"course_id": course_id, "completed": False},
            sort=[("last_accessed", -1)],
        )
        return self._to_model(document) if document else None
