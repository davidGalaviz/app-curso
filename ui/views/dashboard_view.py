from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from services.course_service import CourseService
from services.progress_service import ProgressService
from ui.widgets.course_card import CourseCard
from utils.helpers import apply_shadow, format_minutes_label


class StatCard(QFrame):
    def __init__(self, value: str, label: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setMinimumHeight(90)
        apply_shadow(self, blur_radius=14, y_offset=3)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        value_label = QLabel(value)
        value_label.setObjectName("StatValue")
        text_label = QLabel(label)
        text_label.setObjectName("StatLabel")
        layout.addWidget(value_label)
        layout.addWidget(text_label)


class DashboardView(QWidget):
    """
    Vista principal al iniciar la aplicación: continuar donde me quedé,
    cursos en progreso, completados, tiempo estudiado hoy, meta diaria
    y cursos recientes — todo en formato de dashboard moderno.
    """

    course_opened = Signal(object)  # Course

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.course_service = CourseService()
        self.progress_service = ProgressService()
        self._build_ui()

    def _build_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer_layout.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)

        self.layout_ = QVBoxLayout(content)
        self.layout_.setContentsMargins(28, 24, 28, 28)
        self.layout_.setSpacing(20)

        title = QLabel("Buen día 👋")
        title.setObjectName("TopBarTitle")
        self.layout_.addWidget(title)

        self.stats_row = QHBoxLayout()
        self.stats_row.setSpacing(16)
        self.layout_.addLayout(self.stats_row)

        self.continue_heading = QLabel("Continuar donde me quedé")
        self.continue_heading.setObjectName("SectionHeading")
        self.layout_.addWidget(self.continue_heading)

        self.continue_container = QVBoxLayout()
        self.continue_container.setSpacing(10)
        self.layout_.addLayout(self.continue_container)

        self.recent_heading = QLabel("Cursos recientes")
        self.recent_heading.setObjectName("SectionHeading")
        self.layout_.addWidget(self.recent_heading)

        self.recent_grid = QGridLayout()
        self.recent_grid.setSpacing(16)
        self.layout_.addLayout(self.recent_grid)

        self.layout_.addStretch()

        self.refresh()

    def refresh(self) -> None:
        self._clear_layout(self.stats_row)
        self._clear_layout(self.continue_container)
        self._clear_grid(self.recent_grid)

        courses = self.course_service.list_courses()
        in_progress = [c for c in courses if c.status.value == "in_progress"]
        completed = [c for c in courses if c.status.value == "completed"]

        minutes_today = self.progress_service.get_time_studied_today_minutes()
        goal_minutes = self.progress_service.get_daily_goal_minutes()

        self.stats_row.addWidget(StatCard(str(len(in_progress)), "Cursos en progreso"))
        self.stats_row.addWidget(StatCard(str(len(completed)), "Cursos completados"))
        self.stats_row.addWidget(StatCard(format_minutes_label(minutes_today), "Tiempo estudiado hoy"))

        goal_card = self._build_goal_card(minutes_today, goal_minutes)
        self.stats_row.addWidget(goal_card)

        continue_items = self.progress_service.get_continue_watching(limit=4)
        if not continue_items:
            empty = QLabel("Aún no tienes cursos en progreso. ¡Empieza uno desde la Biblioteca!")
            empty.setObjectName("CardSubtitle")
            self.continue_container.addWidget(empty)
        else:
            for item in continue_items:
                self.continue_container.addWidget(self._build_continue_row(item))

        recent_courses = self.course_service.course_repo.get_recent(limit=6)
        for index, course in enumerate(recent_courses):
            card = CourseCard(course)
            card.clicked.connect(self.course_opened.emit)
            self.recent_grid.addWidget(card, index // 3, index % 3)

    def _build_goal_card(self, minutes_today: float, goal_minutes: int) -> QFrame:
        card = QFrame()
        card.setObjectName("StatCard")
        card.setMinimumHeight(90)
        apply_shadow(card, blur_radius=14, y_offset=3)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(6)

        label = QLabel(f"Meta diaria · {goal_minutes} min")
        label.setObjectName("StatLabel")
        layout.addWidget(label)

        progress = QProgressBar()
        progress.setRange(0, max(goal_minutes, 1))
        progress.setValue(min(int(minutes_today), goal_minutes))
        progress.setTextVisible(False)
        layout.addWidget(progress)
        return card

    def _build_continue_row(self, item) -> QFrame:
        row = QFrame()
        row.setObjectName("Card")
        apply_shadow(row, blur_radius=12, y_offset=2)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(16, 12, 16, 12)

        text_layout = QVBoxLayout()
        title = QLabel(item.item_title)
        title.setObjectName("CardTitle")
        subtitle = QLabel(item.course_title)
        subtitle.setObjectName("CardSubtitle")
        text_layout.addWidget(title)
        text_layout.addWidget(subtitle)
        layout.addLayout(text_layout, 1)

        continue_button = QPushButton("Continuar ▶")
        continue_button.setObjectName("PrimaryButton")
        continue_button.clicked.connect(lambda: self._open_course_by_id(item.course_id))
        layout.addWidget(continue_button)
        return row

    def _open_course_by_id(self, course_id) -> None:
        course = self.course_service.course_repo.get_by_id(course_id)
        if course:
            self.course_opened.emit(course)

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    @staticmethod
    def _clear_grid(layout: QGridLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
