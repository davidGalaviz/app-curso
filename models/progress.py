from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class ItemType(str, Enum):
    LESSON = "lesson"
    QUIZ = "quiz"


@dataclass
class Progress:
    """
    Registro de avance de un item (lección o quiz) dentro de un curso.

    Un único documento por (course_id, item_id): la unicidad la
    garantiza `ProgressRepository.upsert`, que siempre busca por esa
    combinación antes de crear o actualizar el registro.
    """

    course_id: str
    item_id: str
    item_type: ItemType
    completed: bool = False
    video_position_seconds: float = 0.0
    time_spent_seconds: float = 0.0
    quiz_score_percent: Optional[float] = None
    quiz_attempts: int = 0
    quiz_passed: bool = False
    last_accessed: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "course_id": self.course_id,
            "item_id": self.item_id,
            "item_type": self.item_type.value if isinstance(self.item_type, ItemType) else self.item_type,
            "completed": self.completed,
            "video_position_seconds": self.video_position_seconds,
            "time_spent_seconds": self.time_spent_seconds,
            "quiz_score_percent": self.quiz_score_percent,
            "quiz_attempts": self.quiz_attempts,
            "quiz_passed": self.quiz_passed,
            "last_accessed": self.last_accessed,
        }
        if self.id is not None:
            data["_id"] = self.id
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Progress":
        return Progress(
            id=data.get("_id"),
            course_id=data["course_id"],
            item_id=data["item_id"],
            item_type=ItemType(data.get("item_type", ItemType.LESSON.value)),
            completed=data.get("completed", False),
            video_position_seconds=data.get("video_position_seconds", 0.0),
            time_spent_seconds=data.get("time_spent_seconds", 0.0),
            quiz_score_percent=data.get("quiz_score_percent"),
            quiz_attempts=data.get("quiz_attempts", 0),
            quiz_passed=data.get("quiz_passed", False),
            last_accessed=data.get("last_accessed", datetime.now(timezone.utc)),
        )
