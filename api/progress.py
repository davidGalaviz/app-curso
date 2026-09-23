from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from models.progress import ItemType
from services.course_service import CourseService
from services.progress_service import ProgressService
from services.quiz_service import QuizService

router = APIRouter(prefix="/api/progress", tags=["progress"])
progress_service = ProgressService()
course_service = CourseService()


@router.get("/lesson/{lesson_id}")
def get_lesson_progress(lesson_id: str, course_id: str) -> dict:
    record = progress_service.progress_repo.get_for_item(course_id, lesson_id)
    return {
        "completed": bool(record and record.completed),
        "video_position_seconds": record.video_position_seconds if record else 0.0,
    }


@router.post("/lesson/{lesson_id}/complete")
def mark_lesson_completed(lesson_id: str, payload: dict = Body(...)) -> dict:
    course_id = payload.get("course_id")
    completed = bool(payload.get("completed", True))
    if not course_id:
        raise HTTPException(status_code=400, detail="Falta course_id")
    progress_service.mark_lesson_completed(course_id, lesson_id, completed)
    course_service.recalculate_course_progress(course_id)
    return {"completed": completed}


@router.post("/lesson/{lesson_id}/video-position")
def save_video_position(lesson_id: str, payload: dict = Body(...)) -> dict:
    course_id = payload.get("course_id")
    seconds = float(payload.get("seconds", 0))
    if not course_id:
        raise HTTPException(status_code=400, detail="Falta course_id")
    progress_service.save_video_position(course_id, lesson_id, seconds)
    return {"saved": True}


@router.post("/time-spent")
def add_time_spent(payload: dict = Body(...)) -> dict:
    course_id = payload.get("course_id")
    item_id = payload.get("item_id")
    item_type = ItemType(payload.get("item_type", ItemType.LESSON.value))
    seconds = float(payload.get("seconds", 0))
    if not course_id or not item_id:
        raise HTTPException(status_code=400, detail="Faltan course_id/item_id")
    progress_service.add_time_spent(course_id, item_id, item_type, seconds)
    return {"saved": True}


@router.post("/quiz/{quiz_id}/attempt")
def submit_quiz_attempt(quiz_id: str, payload: dict = Body(...)) -> dict:
    course_id = payload.get("course_id")
    answers = payload.get("answers", {})
    if not course_id:
        raise HTTPException(status_code=400, detail="Falta course_id")
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")

    result = QuizService.grade_quiz(quiz, answers)
    progress_service.record_quiz_attempt(course_id, quiz_id, result.score_percent, result.passed)
    course_service.recalculate_course_progress(course_id)

    return {
        "score_percent": result.score_percent,
        "passed": result.passed,
        "correct_count": result.correct_count,
        "total_count": result.total_count,
        "per_question": result.per_question,
    }


@router.get("/dashboard")
def get_dashboard() -> dict:
    courses = course_service.list_courses()
    in_progress = [c for c in courses if c.status.value == "in_progress"]
    completed = [c for c in courses if c.status.value == "completed"]
    minutes_today = progress_service.get_time_studied_today_minutes()
    goal_minutes = progress_service.get_daily_goal_minutes()

    continue_items = []
    for item in progress_service.get_continue_watching(limit=6):
        continue_items.append(
            {
                "course_id": item.course_id,
                "course_title": item.course_title,
                "item_id": item.item_id,
                "item_type": item.item_type.value,
                "item_title": item.item_title,
                "video_position_seconds": item.video_position_seconds,
            }
        )

    from api.serializers import course_to_json

    recent = course_service.course_repo.get_recent(limit=6)

    return {
        "in_progress_count": len(in_progress),
        "completed_count": len(completed),
        "minutes_today": minutes_today,
        "goal_minutes": goal_minutes,
        "continue_watching": continue_items,
        "recent_courses": [course_to_json(c) for c in recent],
    }
