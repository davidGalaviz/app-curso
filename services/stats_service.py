"""
Estadísticas de estudio agregadas: rachas de días, tiempo total,
mejor día, y un desglose por curso (progreso, tiempo invertido,
lecciones completadas y quizzes aprobados).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from database.repositories.course_repository import CourseRepository
from database.repositories.daily_activity_repository import DailyActivityRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.progress_repository import ProgressRepository
from database.repositories.quiz_repository import QuizRepository


@dataclass
class CourseStats:
    course_id: str
    title: str
    progress_percent: float
    time_spent_seconds: float
    lessons_completed: int
    lessons_total: int
    quizzes_passed: int
    quizzes_total: int


@dataclass
class StatsSummary:
    total_time_seconds: float = 0.0
    total_lessons_completed: int = 0
    total_quizzes_passed: int = 0
    current_streak_days: int = 0
    longest_streak_days: int = 0
    best_day: tuple[str, float] | None = None  # (fecha ISO, segundos)
    daily_minutes_last_14_days: list[tuple[str, float]] = field(default_factory=list)
    per_course: list[CourseStats] = field(default_factory=list)


class StatsService:
    def __init__(self) -> None:
        self.course_repo = CourseRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.progress_repo = ProgressRepository()
        self.daily_activity_repo = DailyActivityRepository()

    def get_summary(self) -> StatsSummary:
        summary = StatsSummary()
        daily = self.daily_activity_repo.get_all()

        summary.total_time_seconds = sum(daily.values())
        if daily:
            best_date, best_seconds = max(daily.items(), key=lambda kv: kv[1])
            summary.best_day = (best_date, best_seconds)

        active_dates = {
            datetime.fromisoformat(day).date() if isinstance(day, str) else day
            for day, seconds in daily.items()
            if seconds > 0
        }
        summary.current_streak_days = self._current_streak(active_dates)
        summary.longest_streak_days = self._longest_streak(active_dates)
        summary.daily_minutes_last_14_days = self._last_n_days(daily, 14)

        courses = self.course_repo.get_all()
        for course in courses:
            lessons = self.lesson_repo.get_by_course(course.id)
            quizzes = self.quiz_repo.get_by_course(course.id)
            progress_records = {p.item_id: p for p in self.progress_repo.get_all_for_course(course.id)}

            lessons_completed = sum(1 for lesson in lessons if progress_records.get(lesson.id) and progress_records[lesson.id].completed)
            quizzes_passed = sum(1 for quiz in quizzes if progress_records.get(quiz.id) and progress_records[quiz.id].quiz_passed)
            time_spent = sum(p.time_spent_seconds for p in progress_records.values())

            summary.total_lessons_completed += lessons_completed
            summary.total_quizzes_passed += quizzes_passed

            summary.per_course.append(
                CourseStats(
                    course_id=course.id,
                    title=course.title,
                    progress_percent=course.progress_percent,
                    time_spent_seconds=time_spent,
                    lessons_completed=lessons_completed,
                    lessons_total=len(lessons),
                    quizzes_passed=quizzes_passed,
                    quizzes_total=len(quizzes),
                )
            )

        summary.per_course.sort(key=lambda c: c.time_spent_seconds, reverse=True)
        return summary

    @staticmethod
    def _current_streak(active_dates: set[date]) -> int:
        if not active_dates:
            return 0
        today = datetime.now().date()
        cursor = today if today in active_dates else today - timedelta(days=1)
        if cursor not in active_dates:
            return 0
        streak = 0
        while cursor in active_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    @staticmethod
    def _longest_streak(active_dates: set[date]) -> int:
        if not active_dates:
            return 0
        longest = 0
        for day in active_dates:
            # Solo cuenta el inicio de cada racha para no recorrer de más.
            if day - timedelta(days=1) in active_dates:
                continue
            length = 1
            cursor = day
            while cursor + timedelta(days=1) in active_dates:
                cursor += timedelta(days=1)
                length += 1
            longest = max(longest, length)
        return longest

    @staticmethod
    def _last_n_days(daily: dict[str, float], n: int) -> list[tuple[str, float]]:
        today = datetime.now().date()
        result = []
        for offset in range(n - 1, -1, -1):
            day = today - timedelta(days=offset)
            key = day.isoformat()
            result.append((key, daily.get(key, 0.0)))
        return result
