from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


from database.repositories.course_repository import CourseRepository
from database.repositories.daily_activity_repository import DailyActivityRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.progress_repository import ProgressRepository
from database.repositories.quiz_repository import QuizRepository
from database.repositories.settings_repository import SettingsRepository
from models.progress import ItemType, Progress


@dataclass
class ContinueWatchingItem:
    course_id: str
    course_title: str
    item_id: str
    item_type: ItemType
    item_title: str
    video_position_seconds: float = 0.0


class ProgressService:
    """
    Servicio dedicado al seguimiento de avance: guardar posición de
    video, marcar lecciones/quizzes completados y alimentar el
    dashboard (tiempo estudiado hoy, meta diaria, "continuar donde
    me quedé").
    """

    def __init__(self) -> None:
        self.progress_repo = ProgressRepository()
        self.course_repo = CourseRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.settings_repo = SettingsRepository()
        self.daily_activity_repo = DailyActivityRepository()

    def mark_lesson_completed(self, course_id: str, lesson_id: str, completed: bool = True) -> None:
        record = self.progress_repo.get_for_item(course_id, lesson_id) or Progress(
            course_id=course_id, item_id=lesson_id, item_type=ItemType.LESSON
        )
        record.completed = completed
        self.progress_repo.upsert(record)

    def save_video_position(self, course_id: str, lesson_id: str, position_seconds: float) -> None:
        record = self.progress_repo.get_for_item(course_id, lesson_id) or Progress(
            course_id=course_id, item_id=lesson_id, item_type=ItemType.LESSON
        )
        record.video_position_seconds = position_seconds
        self.progress_repo.upsert(record)

    def add_time_spent(self, course_id: str, item_id: str, item_type: ItemType, seconds: float) -> None:
        record = self.progress_repo.get_for_item(course_id, item_id) or Progress(
            course_id=course_id, item_id=item_id, item_type=item_type
        )
        record.time_spent_seconds += seconds
        self.progress_repo.upsert(record)

        today_str = datetime.now(timezone.utc).date().isoformat()
        self.daily_activity_repo.add_seconds(today_str, seconds)

    def record_quiz_attempt(
        self, course_id: str, quiz_id: str, score_percent: float, passed: bool
    ) -> None:
        record = self.progress_repo.get_for_item(course_id, quiz_id) or Progress(
            course_id=course_id, item_id=quiz_id, item_type=ItemType.QUIZ
        )
        record.quiz_attempts += 1
        record.quiz_score_percent = score_percent
        record.quiz_passed = record.quiz_passed or passed
        record.completed = record.quiz_passed
        self.progress_repo.upsert(record)

    def get_time_studied_today_minutes(self) -> float:
        seconds = self.progress_repo.get_time_spent_today_seconds()
        return round(seconds / 60, 1)

    def get_daily_goal_minutes(self) -> int:
        return self.settings_repo.get_daily_goal_minutes()

    def set_daily_goal_minutes(self, minutes: int) -> None:
        self.settings_repo.set_daily_goal_minutes(minutes)

    def get_continue_watching(self, limit: int = 5) -> list[ContinueWatchingItem]:
        items: list[ContinueWatchingItem] = []
        for course in self.course_repo.get_in_progress(limit=limit):
            record = self.progress_repo.get_continue_item(course.id)
            if not record:
                continue
            if record.item_type == ItemType.LESSON:
                lesson = self.lesson_repo.find_by_id(record.item_id)
                if not lesson:
                    continue
                items.append(
                    ContinueWatchingItem(
                        course_id=course.id,
                        course_title=course.title,
                        item_id=lesson.id,
                        item_type=ItemType.LESSON,
                        item_title=lesson.title,
                        video_position_seconds=record.video_position_seconds,
                    )
                )
            else:
                quiz = self.quiz_repo.find_by_id(record.item_id)
                if not quiz:
                    continue
                items.append(
                    ContinueWatchingItem(
                        course_id=course.id,
                        course_title=course.title,
                        item_id=quiz.id,
                        item_type=ItemType.QUIZ,
                        item_title=quiz.title,
                    )
                )
        return items
