from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.stats_service import StatsService
from ui.widgets.mini_bar_chart import MiniBarChart
from ui.widgets.stat_card import StatCard
from utils.helpers import apply_shadow, format_minutes_label


def _format_hours_minutes(total_seconds: float) -> str:
    total_minutes = int(total_seconds // 60)
    hours, minutes = divmod(total_minutes, 60)
    if hours:
        return f"{hours}h {minutes}min"
    return f"{minutes} min"


class StatsView(QWidget):
    """Estadísticas de estudio: rachas, tiempo total, mejor día y desglose por curso."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.stats_service = StatsService()
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)

        self.layout_ = QVBoxLayout(content)
        self.layout_.setContentsMargins(28, 24, 28, 28)
        self.layout_.setSpacing(20)

        title = QLabel("📊 Estadísticas")
        title.setObjectName("TopBarTitle")
        self.layout_.addWidget(title)

        self.stats_grid = QGridLayout()
        self.stats_grid.setSpacing(16)
        self.layout_.addLayout(self.stats_grid)

        chart_heading = QLabel("Últimos 14 días")
        chart_heading.setObjectName("SectionHeading")
        self.layout_.addWidget(chart_heading)

        self.chart_card = QFrame()
        self.chart_card.setObjectName("Card")
        apply_shadow(self.chart_card, blur_radius=14, y_offset=3)
        chart_layout = QVBoxLayout(self.chart_card)
        chart_layout.setContentsMargins(18, 16, 18, 12)
        self.chart = MiniBarChart()
        chart_layout.addWidget(self.chart)
        self.layout_.addWidget(self.chart_card)

        courses_heading = QLabel("Por curso")
        courses_heading.setObjectName("SectionHeading")
        self.layout_.addWidget(courses_heading)

        self.courses_container = QVBoxLayout()
        self.courses_container.setSpacing(10)
        self.layout_.addLayout(self.courses_container)

        self.layout_.addStretch()

        self.refresh()

    def refresh(self) -> None:
        summary = self.stats_service.get_summary()

        self._clear_layout(self.stats_grid)
        cards = [
            StatCard(_format_hours_minutes(summary.total_time_seconds), "Tiempo total estudiado"),
            StatCard(f"{summary.current_streak_days} 🔥", "Racha actual (días)"),
            StatCard(f"{summary.longest_streak_days}", "Racha más larga (días)"),
            StatCard(str(summary.total_lessons_completed), "Lecciones completadas"),
            StatCard(str(summary.total_quizzes_passed), "Quizzes aprobados"),
            StatCard(self._format_best_day(summary.best_day), "Mejor día"),
        ]
        for index, card in enumerate(cards):
            self.stats_grid.addWidget(card, index // 3, index % 3)

        chart_data = [
            (self._short_day_label(day), seconds / 60)
            for day, seconds in summary.daily_minutes_last_14_days
        ]
        self.chart.set_data(chart_data)

        self._clear_layout(self.courses_container)
        if not summary.per_course:
            empty = QLabel("Todavía no hay actividad registrada en ningún curso.")
            empty.setObjectName("CardSubtitle")
            self.courses_container.addWidget(empty)
        else:
            for course_stats in summary.per_course:
                self.courses_container.addWidget(self._build_course_row(course_stats))

    def _build_course_row(self, course_stats) -> QFrame:
        row = QFrame()
        row.setObjectName("Card")
        apply_shadow(row, blur_radius=10, y_offset=2)
        layout = QVBoxLayout(row)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        header = QHBoxLayout()
        title = QLabel(course_stats.title)
        title.setObjectName("CardTitle")
        header.addWidget(title)
        header.addStretch()
        time_label = QLabel(_format_hours_minutes(course_stats.time_spent_seconds))
        time_label.setObjectName("CardSubtitle")
        header.addWidget(time_label)
        layout.addLayout(header)

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setValue(int(course_stats.progress_percent))
        progress.setTextVisible(False)
        layout.addWidget(progress)

        detail = QLabel(
            f"{course_stats.lessons_completed}/{course_stats.lessons_total} lecciones · "
            f"{course_stats.quizzes_passed}/{course_stats.quizzes_total} quizzes aprobados"
        )
        detail.setObjectName("CardSubtitle")
        layout.addWidget(detail)

        return row

    @staticmethod
    def _format_best_day(best_day) -> str:
        if not best_day:
            return "—"
        date_str, seconds = best_day
        try:
            parsed = datetime.fromisoformat(date_str)
            label = parsed.strftime("%d/%m")
        except ValueError:
            label = date_str
        return f"{label} ({format_minutes_label(seconds / 60)})"

    @staticmethod
    def _short_day_label(date_str: str) -> str:
        try:
            parsed = datetime.fromisoformat(date_str)
            return parsed.strftime("%d/%m")
        except ValueError:
            return date_str

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
