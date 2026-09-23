from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass
class Section:
    """
    Nodo del árbol jerárquico de un curso.

    Un Section puede ser hijo de otro Section (parent_id) o hijo directo
    del curso (parent_id=None). No hay límite de profundidad: la app
    construye el árbol en memoria a partir de (course_id, parent_id).

    Las lecciones y quizzes cuelgan de un Section a través de su
    section_id, y cada uno guarda su propio "order" para permitir
    intercalarlos libremente (ej: lección, quiz, lección).
    """

    course_id: str
    title: str
    parent_id: Optional[str] = None
    order: int = 0
    id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    deleted_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "course_id": self.course_id,
            "parent_id": self.parent_id,
            "title": self.title,
            "order": self.order,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "deleted_at": self.deleted_at,
        }
        if self.id is not None:
            data["_id"] = self.id
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Section":
        return Section(
            id=data.get("_id"),
            course_id=data["course_id"],
            parent_id=data.get("parent_id"),
            title=data.get("title", ""),
            order=data.get("order", 0),
            created_at=data.get("created_at", datetime.now(timezone.utc)),
            updated_at=data.get("updated_at", datetime.now(timezone.utc)),
            deleted_at=data.get("deleted_at"),
        )
