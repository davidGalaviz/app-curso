from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class QuestionType(str, Enum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    MATCHING = "matching"
    ORDERING = "ordering"
    SHORT_ANSWER = "short_answer"


@dataclass
class Question:
    """
    Representa una pregunta de cualquier tipo.

    El significado de `options`/`correct` cambia según `type`:
      - single_choice:  options=["A","B","C"], correct=["A"]
      - multiple_choice: options=["A","B","C"], correct=["A","C"]
      - true_false:      options=["Verdadero","Falso"], correct=["Verdadero"]
      - matching:        options=[{"left":"1","right":"a"}, ...], correct=igual
      - ordering:        options=["paso1","paso2","paso3"] en el orden correcto
      - short_answer:    options=[], correct=["respuesta esperada", "alias"]
    """

    type: QuestionType
    prompt: str
    options: list[Any] = field(default_factory=list)
    correct: list[Any] = field(default_factory=list)
    explanation: str = ""
    points: float = 1.0
    order: int = 0
    question_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def to_dict(self) -> dict[str, Any]:
        return {
            "question_id": self.question_id,
            "type": self.type.value if isinstance(self.type, QuestionType) else self.type,
            "prompt": self.prompt,
            "options": self.options,
            "correct": self.correct,
            "explanation": self.explanation,
            "points": self.points,
            "order": self.order,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Question":
        return Question(
            question_id=data.get("question_id", uuid.uuid4().hex),
            type=QuestionType(data.get("type", QuestionType.SINGLE_CHOICE.value)),
            prompt=data.get("prompt", ""),
            options=data.get("options", []),
            correct=data.get("correct", []),
            explanation=data.get("explanation", ""),
            points=data.get("points", 1.0),
            order=data.get("order", 0),
        )


@dataclass
class QuizSettings:
    min_score_percent: float = 60.0
    max_attempts: int = 0  # 0 = ilimitado
    shuffle_questions: bool = False
    shuffle_answers: bool = False
    show_explanations: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "min_score_percent": self.min_score_percent,
            "max_attempts": self.max_attempts,
            "shuffle_questions": self.shuffle_questions,
            "shuffle_answers": self.shuffle_answers,
            "show_explanations": self.show_explanations,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "QuizSettings":
        return QuizSettings(
            min_score_percent=data.get("min_score_percent", 60.0),
            max_attempts=data.get("max_attempts", 0),
            shuffle_questions=data.get("shuffle_questions", False),
            shuffle_answers=data.get("shuffle_answers", False),
            show_explanations=data.get("show_explanations", True),
        )


@dataclass
class Quiz:
    course_id: str
    section_id: str
    title: str
    questions: list[Question] = field(default_factory=list)
    settings: QuizSettings = field(default_factory=QuizSettings)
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
            "questions": [q.to_dict() for q in sorted(self.questions, key=lambda q: q.order)],
            "settings": self.settings.to_dict(),
            "order": self.order,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "deleted_at": self.deleted_at,
        }
        if self.id is not None:
            data["_id"] = self.id
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Quiz":
        return Quiz(
            id=data.get("_id"),
            course_id=data["course_id"],
            section_id=data["section_id"],
            title=data.get("title", ""),
            questions=[Question.from_dict(q) for q in data.get("questions", [])],
            settings=QuizSettings.from_dict(data.get("settings", {})),
            order=data.get("order", 0),
            created_at=data.get("created_at", datetime.now(timezone.utc)),
            updated_at=data.get("updated_at", datetime.now(timezone.utc)),
            deleted_at=data.get("deleted_at"),
        )
