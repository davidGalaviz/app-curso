from __future__ import annotations

import uuid

from fastapi import APIRouter, Body, HTTPException

from api.serializers import quiz_to_json
from models.quiz import Question, QuestionType, Quiz, QuizSettings
from services.course_service import CourseService

router = APIRouter(tags=["quizzes"])
course_service = CourseService()


def _questions_from_payload(raw_questions: list[dict]) -> list[Question]:
    questions = []
    for index, raw in enumerate(raw_questions or []):
        questions.append(
            Question(
                question_id=raw.get("question_id") or uuid.uuid4().hex,
                type=QuestionType(raw["type"]),
                prompt=raw.get("prompt", ""),
                options=raw.get("options", []),
                correct=raw.get("correct", []),
                explanation=raw.get("explanation", ""),
                points=raw.get("points", 1.0),
                order=raw.get("order", index),
            )
        )
    return questions


@router.post("/api/sections/{section_id}/quizzes")
def create_quiz(section_id: str, payload: dict = Body(...)) -> dict:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título es obligatorio")
    section = course_service.section_repo.find_by_id(section_id)
    if section is None:
        raise HTTPException(status_code=404, detail="Sección no encontrada")
    quiz_id = course_service.add_quiz(section.course_id, section_id, title)
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    return quiz_to_json(quiz)


@router.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: str, for_edit: bool = False) -> dict:
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")
    # `for_edit=true` (Modo Creador) incluye las respuestas correctas;
    # de lo contrario (Modo Estudiante) se ocultan.
    return quiz_to_json(quiz, include_answers=for_edit)


@router.put("/api/quizzes/{quiz_id}")
def update_quiz(quiz_id: str, payload: dict = Body(...)) -> dict:
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")
    quiz.title = (payload.get("title") or quiz.title).strip()
    if "questions" in payload:
        quiz.questions = _questions_from_payload(payload["questions"])
    if "settings" in payload:
        quiz.settings = QuizSettings.from_dict(payload["settings"])
    course_service.quiz_repo.replace(quiz)
    return quiz_to_json(quiz)


@router.delete("/api/quizzes/{quiz_id}")
def delete_quiz(quiz_id: str) -> dict:
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")
    course_service.quiz_repo.soft_delete(quiz_id)
    return {"moved_to_trash": True}


@router.post("/api/quizzes/{quiz_id}/duplicate")
def duplicate_quiz(quiz_id: str) -> dict:
    quiz = course_service.quiz_repo.find_by_id(quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz no encontrado")
    new_order = course_service.quiz_repo.next_order(quiz.section_id)
    duplicate = Quiz(
        course_id=quiz.course_id,
        section_id=quiz.section_id,
        title=f"{quiz.title} (copia)",
        questions=quiz.questions,
        settings=quiz.settings,
        order=new_order,
    )
    new_id = course_service.quiz_repo.insert(duplicate)
    new_quiz = course_service.quiz_repo.find_by_id(new_id)
    return quiz_to_json(new_quiz)
