from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from bson import ObjectId


class CourseLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class CourseStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


@dataclass
class Course:
    title: str
    description: str = ""
    category: str = "General"
    level: CourseLevel = CourseLevel.BEGINNER
    status: CourseStatus = CourseStatus.NOT_STARTED
    cover_path: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    progress_percent: float = 0.0
    id: Optional[ObjectId] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        data = {
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "level": self.level.value if isinstance(self.level, CourseLevel) else self.level,
            "status": self.status.value if isinstance(self.status, CourseStatus) else self.status,
            "cover_path": self.cover_path,
            "tags": self.tags,
            "progress_percent": self.progress_percent,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        if self.id is not None:
            data["_id"] = self.id
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Course":
        return Course(
            id=data.get("_id"),
            title=data.get("title", ""),
            description=data.get("description", ""),
            category=data.get("category", "General"),
            level=CourseLevel(data.get("level", CourseLevel.BEGINNER.value)),
            status=CourseStatus(data.get("status", CourseStatus.NOT_STARTED.value)),
            cover_path=data.get("cover_path"),
            tags=data.get("tags", []),
            progress_percent=data.get("progress_percent", 0.0),
            created_at=data.get("created_at", datetime.now(timezone.utc)),
            updated_at=data.get("updated_at", datetime.now(timezone.utc)),
        )
