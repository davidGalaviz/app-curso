from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Body, HTTPException

from api.serializers import course_to_json, tree_node_to_json
from models.course import Course, CourseLevel, CourseStatus
from services.course_export_service import CourseExportService
from services.course_service import CourseService

router = APIRouter(prefix="/api/courses", tags=["courses"])
course_service = CourseService()
export_service = CourseExportService()


@router.get("")
def list_courses() -> list[dict]:
    return [course_to_json(c) for c in course_service.list_courses()]


@router.post("")
def create_course(payload: dict = Body(...)) -> dict:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título es obligatorio")
    course = Course(
        title=title,
        description=payload.get("description", ""),
        category=payload.get("category", "General"),
        level=CourseLevel(payload.get("level", CourseLevel.BEGINNER.value)),
        cover_path=payload.get("cover_path"),
    )
    course_id = course_service.create_course(course)
    course.id = course_id
    return course_to_json(course)


@router.get("/{course_id}")
def get_course(course_id: str) -> dict:
    course = course_service.course_repo.find_by_id(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Curso no encontrado")
    return course_to_json(course)


@router.put("/{course_id}")
def update_course(course_id: str, payload: dict = Body(...)) -> dict:
    course = course_service.course_repo.find_by_id(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Curso no encontrado")
    course.title = (payload.get("title") or course.title).strip()
    course.description = payload.get("description", course.description)
    course.category = payload.get("category", course.category)
    if "level" in payload:
        course.level = CourseLevel(payload["level"])
    if "cover_path" in payload:
        course.cover_path = payload["cover_path"]
    course_service.update_course(course)
    return course_to_json(course)


@router.delete("/{course_id}")
def delete_course(course_id: str) -> dict:
    course_service.delete_course(course_id)
    return {"deleted": True}


@router.get("/{course_id}/tree")
def get_tree(course_id: str) -> list[dict]:
    roots = course_service.build_tree(course_id)
    return [tree_node_to_json(node) for node in roots]


@router.post("/{course_id}/recalculate-progress")
def recalculate_progress(course_id: str) -> dict:
    percent = course_service.recalculate_course_progress(course_id)
    return {"progress_percent": percent}


@router.get("/{course_id}/export/preflight")
def export_preflight(course_id: str) -> dict:
    result = export_service.preflight("course", course_id)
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


@router.post("/{course_id}/export")
def export_course(course_id: str, payload: dict = Body(...)) -> dict:
    destination_dir = payload.get("destination_dir")
    as_zip = bool(payload.get("as_zip", True))
    if not destination_dir:
        raise HTTPException(status_code=400, detail="Falta la carpeta destino (destination_dir)")
    try:
        result = export_service.export("course", course_id, Path(destination_dir), as_zip=as_zip)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "output_path": str(result.output_path),
        "title": result.title,
        "media_files_copied": result.media_files_copied,
        "warnings": result.warnings,
    }
