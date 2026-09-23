from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class BlockType(str, Enum):
    TEXT = "text"
    VIDEO = "video"
    PDF = "pdf"
    IMAGE = "image"
    FILE = "file"
    CODE = "code"
    LINK = "link"
    NOTE = "note"
    LIST = "list"


@dataclass
class ContentBlock:
    """
    Bloque individual dentro del editor de lecciones.

    `data` es intencionalmente un diccionario libre porque cada tipo de
    bloque necesita campos distintos:
      - text:  {"html": "<p>...</p>"}
      - video: {"path": "D:/.../clase01.mp4", "filename": "clase01.mp4"}
      - pdf:   {"path": "...", "filename": "..."}
      - image: {"path": "...", "filename": "..."}
      - file:  {"path": "...", "filename": "..."}
      - code:  {"code": "...", "language": "python"}
      - link:  {"url": "...", "label": "..."}
      - note:  {"text": "...", "color": "#facc15"}
      - list:  {"items": ["...", "..."], "ordered": False}

    Solo se guarda la ruta absoluta de archivos: nunca se copian ni
    mueven videos, PDFs, imágenes o adjuntos.
    """

    type: BlockType
    data: dict[str, Any] = field(default_factory=dict)
    order: int = 0
    block_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def to_dict(self) -> dict[str, Any]:
        return {
            "block_id": self.block_id,
            "type": self.type.value if isinstance(self.type, BlockType) else self.type,
            "order": self.order,
            "data": self.data,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "ContentBlock":
        return ContentBlock(
            block_id=data.get("block_id", uuid.uuid4().hex),
            type=BlockType(data.get("type", BlockType.TEXT.value)),
            order=data.get("order", 0),
            data=data.get("data", {}),
        )


@dataclass
class Lesson:
    course_id: str
    section_id: str
    title: str
    description: str = ""
    blocks: list[ContentBlock] = field(default_factory=list)
    order: int = 0
    id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    deleted_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "course_id": self.course_id,
            "section_id": self.section_id,
            "title": self.title,
            "description": self.description,
            "blocks": [b.to_dict() for b in sorted(self.blocks, key=lambda b: b.order)],
            "order": self.order,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "deleted_at": self.deleted_at,
        }
        if self.id is not None:
            data["_id"] = self.id
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Lesson":
        return Lesson(
            id=data.get("_id"),
            course_id=data["course_id"],
            section_id=data["section_id"],
            title=data.get("title", ""),
            description=data.get("description", ""),
            blocks=[ContentBlock.from_dict(b) for b in data.get("blocks", [])],
            order=data.get("order", 0),
            created_at=data.get("created_at", datetime.now(timezone.utc)),
            updated_at=data.get("updated_at", datetime.now(timezone.utc)),
            deleted_at=data.get("deleted_at"),
        )
