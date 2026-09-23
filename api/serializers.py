"""
Convierte los modelos y dataclasses de `services`/`models` en
diccionarios listos para responder como JSON. La regla general es
usar los `to_dict()` ya existentes (pensados para el almacenamiento)
y solo renombrar `_id` -> `id` para que el frontend no tenga que
lidiar con el guion bajo.
"""

from __future__ import annotations

from typing import Any

from models.course import Course
from models.lesson import Lesson
from models.progress import Progress
from models.quiz import Quiz
from models.section import Section
from services.course_service import TreeNode


def _normalize_id(data: dict[str, Any]) -> dict[str, Any]:
    if "_id" in data:
        data["id"] = data.pop("_id")
    return data


def course_to_json(course: Course) -> dict[str, Any]:
    return _normalize_id(course.to_dict())


def section_to_json(section: Section) -> dict[str, Any]:
    data = _normalize_id(section.to_dict())
    return data


def lesson_to_json(lesson: Lesson) -> dict[str, Any]:
    return _normalize_id(lesson.to_dict())


def quiz_to_json(quiz: Quiz, include_answers: bool = True) -> dict[str, Any]:
    data = _normalize_id(quiz.to_dict())
    if not include_answers:
        # Para el estudiante resolviendo el quiz: no revelar respuestas correctas.
        for question in data.get("questions", []):
            question.pop("correct", None)
    return data


def progress_to_json(progress: Progress) -> dict[str, Any]:
    return _normalize_id(progress.to_dict())


def tree_node_to_json(node: TreeNode) -> dict[str, Any]:
    return {
        "section": section_to_json(node.section),
        "lessons": [lesson_to_json(l) for l in node.lessons],
        "quizzes": [quiz_to_json(q, include_answers=False) for q in node.quizzes],
        "children": [tree_node_to_json(child) for child in node.children],
    }
