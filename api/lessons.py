from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Body, HTTPException

from api.serializers import lesson_to_json
from models.lesson import BlockType, ContentBlock, Lesson
from services.course_export_service import CourseExportService
from services.course_service import CourseService

router = APIRouter(tags=["lessons"])
course_service = CourseService()
export_service = CourseExportService()


def _blocks_from_payload(raw_blocks: list[dict]) -> list[ContentBlock]:
    blocks = []
    for index, raw in enumerate(raw_blocks or []):
        blocks.append(
            ContentBlock(
                block_id=raw.get("block_id") or uuid.uuid4().hex,
                type=BlockType(raw["type"]),
                data=raw.get("data", {}),
                order=raw.get("order", index),
            )
        )
    return blocks


@router.post("/api/sections/{section_id}/lessons")
def create_lesson(section_id: str, payload: dict = Body(...)) -> dict:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título es obligatorio")
    section = course_service.section_repo.find_by_id(section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Sección no encontrada")
    lesson_id = course_service.add_lesson(section.course_id, section_id, title)
    lesson = course_service.lesson_repo.find_by_id(lesson_id)
    return lesson_to_json(lesson)


@router.get("/api/lessons/{lesson_id}")
def get_lesson(lesson_id: str) -> dict:
    lesson = course_service.lesson_repo.find_by_id(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lección no encontrada")
    return lesson_to_json(lesson)


@router.put("/api/lessons/{lesson_id}")
def update_lesson(lesson_id: str, payload: dict = Body(...)) -> dict:
    lesson = course_service.lesson_repo.find_by_id(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lección no encontrada")
    lesson.title = (payload.get("title") or lesson.title).strip()
    lesson.description = payload.get("description", lesson.description)
    if "blocks" in payload:
        lesson.blocks = _blocks_from_payload(payload["blocks"])
    course_service.lesson_repo.replace(lesson)
    course_service.recalculate_course_progress(lesson.course_id)
    return lesson_to_json(lesson)


@router.delete("/api/lessons/{lesson_id}")
def delete_lesson(lesson_id: str) -> dict:
    lesson = course_service.lesson_repo.find_by_id(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lección no encontrada")
    course_service.lesson_repo.soft_delete(lesson_id)
    return {"moved_to_trash": True}


@router.post("/api/lessons/{lesson_id}/duplicate")
def duplicate_lesson(lesson_id: str) -> dict:
    lesson = course_service.lesson_repo.find_by_id(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lección no encontrada")
    new_id = course_service.duplicate_lesson(lesson)
    new_lesson = course_service.lesson_repo.find_by_id(new_id)
    return lesson_to_json(new_lesson)


@router.get("/api/lessons/{lesson_id}/export/preflight")
def lesson_export_preflight(lesson_id: str) -> dict:
    result = export_service.preflight("lesson", lesson_id)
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


@router.post("/api/lessons/{lesson_id}/export")
def lesson_export(lesson_id: str, payload: dict = Body(...)) -> dict:
    destination_dir = payload.get("destination_dir")
    as_zip = bool(payload.get("as_zip", True))
    if not destination_dir:
        raise HTTPException(status_code=400, detail="Falta la carpeta destino (destination_dir)")
    try:
        result = export_service.export("lesson", lesson_id, Path(destination_dir), as_zip=as_zip)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "output_path": str(result.output_path),
        "title": result.title,
        "media_files_copied": result.media_files_copied,
        "warnings": result.warnings,
    }
