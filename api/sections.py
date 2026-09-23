from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Body, HTTPException

from api.serializers import section_to_json
from services.course_export_service import CourseExportService
from services.course_service import CourseService

router = APIRouter(tags=["sections"])
course_service = CourseService()
export_service = CourseExportService()


@router.post("/api/courses/{course_id}/sections")
def create_section(course_id: str, payload: dict = Body(...)) -> dict:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título es obligatorio")
    parent_id: Optional[str] = payload.get("parent_id")
    section_id = course_service.add_section(course_id, parent_id, title)
    section = course_service.section_repo.find_by_id(section_id)
    return section_to_json(section)


@router.put("/api/sections/{section_id}")
def rename_section(section_id: str, payload: dict = Body(...)) -> dict:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título es obligatorio")
    course_service.section_repo.update(section_id, {"title": title})
    section = course_service.section_repo.find_by_id(section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Sección no encontrada")
    return section_to_json(section)


@router.delete("/api/sections/{section_id}")
def delete_section(section_id: str) -> dict:
    section = course_service.section_repo.find_by_id(section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Sección no encontrada")
    course_service.soft_delete_section(section.course_id, section_id)
    return {"moved_to_trash": True}


@router.post("/api/sections/{section_id}/duplicate")
def duplicate_section(section_id: str) -> dict:
    section = course_service.section_repo.find_by_id(section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Sección no encontrada")
    new_id = course_service.add_section(section.course_id, section.parent_id, f"{section.title} (copia)")
    new_section = course_service.section_repo.find_by_id(new_id)
    return section_to_json(new_section)


@router.post("/api/sections/reorder")
def reorder_nodes(payload: dict = Body(...)) -> dict:
    """
    payload: {"updates": [{"node_type": "section"|"lesson"|"quiz", "item_id": str,
                            "order": int, "parent_id": str|None}, ...]}
    """
    repos = {
        "section": course_service.section_repo,
        "lesson": course_service.lesson_repo,
        "quiz": course_service.quiz_repo,
    }
    for update in payload.get("updates", []):
        node_type = update.get("node_type")
        item_id = update.get("item_id")
        if node_type not in repos or not item_id:
            continue
        if node_type == "section":
            course_service.section_repo.move(item_id, update.get("parent_id"), update.get("order", 0))
        else:
            repos[node_type].update(item_id, {"order": update.get("order", 0)})
    return {"updated": True}


@router.get("/api/sections/{section_id}/export/preflight")
def section_export_preflight(section_id: str) -> dict:
    result = export_service.preflight("section", section_id)
    return {
        "scope": result.scope,
        "title": result.title,
        "section_count": result.section_count,
        "lesson_count": result.lesson_count,
        "quiz_count": result.quiz_count,
        "existing_file_count": len(result.existing_files),
        "existing_size_bytes": result.existing_size_bytes,
        "missing_files": result.missing_files,
    }


@router.post("/api/sections/{section_id}/export")
def section_export(section_id: str, payload: dict = Body(...)) -> dict:
    destination_dir = payload.get("destination_dir")
    as_zip = bool(payload.get("as_zip", True))
    if not destination_dir:
        raise HTTPException(status_code=400, detail="Falta la carpeta destino (destination_dir)")
    try:
        result = export_service.export("section", section_id, Path(destination_dir), as_zip=as_zip)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "output_path": str(result.output_path),
        "title": result.title,
        "media_files_copied": result.media_files_copied,
        "warnings": result.warnings,
    }
