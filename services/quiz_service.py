from __future__ import annotations

from dataclasses import dataclass, field

from models.quiz import Question, QuestionType, Quiz


@dataclass
class QuizAttemptResult:
    score_percent: float
    passed: bool
    correct_count: int
    total_count: int
    per_question: dict[str, bool] = field(default_factory=dict)


class QuizService:
    """Lógica de calificación pura, sin dependencias de UI ni de almacenamiento."""

    @staticmethod
    def grade_question(question: Question, answer) -> bool:
        if question.type in (QuestionType.SINGLE_CHOICE, QuestionType.TRUE_FALSE):
            return list(answer or []) == list(question.correct)

        if question.type == QuestionType.MULTIPLE_CHOICE:
            return set(answer or []) == set(question.correct)

        if question.type == QuestionType.ORDERING:
            return list(answer or []) == list(question.correct)

        if question.type == QuestionType.MATCHING:
            # answer y correct son listas de pares {"left":..., "right":...}
            normalized_answer = {
                (pair.get("left"), pair.get("right")) for pair in (answer or [])
            }
            normalized_correct = {
                (pair.get("left"), pair.get("right")) for pair in question.correct
            }
            return normalized_answer == normalized_correct

        if question.type == QuestionType.SHORT_ANSWER:
            given = str(answer or "").strip().lower()
            accepted = {str(a).strip().lower() for a in question.correct}
            return given in accepted

        return False

    @classmethod
    def grade_quiz(cls, quiz: Quiz, answers: dict[str, object]) -> QuizAttemptResult:
        per_question: dict[str, bool] = {}
        earned_points = 0.0
        total_points = 0.0

        for question in quiz.questions:
            total_points += question.points
            is_correct = cls.grade_question(question, answers.get(question.question_id))
            per_question[question.question_id] = is_correct
            if is_correct:
                earned_points += question.points

        score_percent = round((earned_points / total_points) * 100, 1) if total_points else 0.0
        passed = score_percent >= quiz.settings.min_score_percent

        return QuizAttemptResult(
            score_percent=score_percent,
            passed=passed,
            correct_count=sum(1 for v in per_question.values() if v),
            total_count=len(quiz.questions),
            per_question=per_question,
        )
