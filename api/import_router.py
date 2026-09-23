from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Body, HTTPException

from services.course_import_service import CourseImportError, CourseImportService

router = APIRouter(prefix="/api/import", tags=["import"])
import_service = CourseImportService()


@router.post("/preview")
def preview_package(payload: dict = Body(...)) -> dict:
    source_path = payload.get("source_path")
    if not source_path:
        raise HTTPException(status_code=400, detail="Falta source_path")
    try:
        preview = import_service.preview(Path(source_path))
    except CourseImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "scope": preview.scope,
        "title": preview.title,
        "section_count": preview.section_count,
        "lesson_count": preview.lesson_count,
        "quiz_count": preview.quiz_count,
        "media_count": preview.media_count,
    }


@router.post("")
def import_package(payload: dict = Body(...)) -> dict:
    source_path = payload.get("source_path")
    target_course_id = payload.get("target_course_id")
    if not source_path:
        raise HTTPException(status_code=400, detail="Falta source_path")
    try:
        result = import_service.import_course(Path(source_path), target_course_id=target_course_id)
    except CourseImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "course_id": result.course_id,
        "course_title": result.course_title,
        "scope": result.scope,
        "warnings": result.warnings,
    }
