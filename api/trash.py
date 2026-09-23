from __future__ import annotations

from fastapi import APIRouter, HTTPException

from services.trash_service import TrashService

router = APIRouter(prefix="/api/trash", tags=["trash"])
trash_service = TrashService()


@router.get("")
def list_trash() -> list[dict]:
    return [
        {
            "node_type": e.node_type,
            "item_id": e.item_id,
            "title": e.title,
            "course_id": e.course_id,
            "course_title": e.course_title,
            "deleted_at": e.deleted_at.isoformat() if e.deleted_at else None,
        }
        for e in trash_service.list_trash()
    ]


@router.post("/{node_type}/{item_id}/restore")
def restore(node_type: str, item_id: str) -> dict:
    if node_type not in ("section", "lesson", "quiz"):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    trash_service.restore(node_type, item_id)
    return {"restored": True}


@router.delete("/{node_type}/{item_id}")
def purge(node_type: str, item_id: str) -> dict:
    if node_type not in ("section", "lesson", "quiz"):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    trash_service.purge(node_type, item_id)
    return {"purged": True}


@router.post("/empty")
def empty_trash() -> dict:
    count = trash_service.empty_trash()
    return {"purged_count": count}
