from __future__ import annotations

from fastapi import APIRouter

from services.stats_service import StatsService

router = APIRouter(prefix="/api/stats", tags=["stats"])
stats_service = StatsService()


@router.get("")
def get_stats() -> dict:
    summary = stats_service.get_summary()
    return {
        "total_time_seconds": summary.total_time_seconds,
        "total_lessons_completed": summary.total_lessons_completed,
        "total_quizzes_passed": summary.total_quizzes_passed,
        "current_streak_days": summary.current_streak_days,
        "longest_streak_days": summary.longest_streak_days,
        "best_day": {"date": summary.best_day[0], "seconds": summary.best_day[1]} if summary.best_day else None,
        "daily_minutes_last_14_days": [
            {"date": day, "minutes": seconds / 60} for day, seconds in summary.daily_minutes_last_14_days
        ],
        "per_course": [
            {
                "course_id": c.course_id,
                "title": c.title,
                "progress_percent": c.progress_percent,
                "time_spent_seconds": c.time_spent_seconds,
                "lessons_completed": c.lessons_completed,
                "lessons_total": c.lessons_total,
                "quizzes_passed": c.quizzes_passed,
                "quizzes_total": c.quizzes_total,
            }
            for c in summary.per_course
        ],
    }
