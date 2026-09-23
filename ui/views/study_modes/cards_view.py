from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from services.course_service import CourseService, TreeNode
from services.progress_service import ProgressService
from ui.widgets.lesson_player_widget import LessonPlayerWidget
from ui.widgets.quiz_player_widget import QuizPlayerWidget
from utils.helpers import apply_shadow


def _count_items(node: TreeNode) -> int:
    total = len(node.lessons) + len(node.quizzes)
    for child in node.children:
        total += _count_items(child)
    return total


def _index_label_widget(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("CardSubtitle")
    return label


class _TopicRow(QFrame):
    """Fila de un tema/sección dentro del hub o de una lista de subtemas."""

    opened = Signal()

    def __init__(self, title: str, count: int, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setCursor(Qt.PointingHandCursor)
        apply_shadow(self, blur_radius=10, y_offset=2)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)

        icon = QLabel("📁")
        icon.setStyleSheet("font-size: 18px;")
        layout.addWidget(icon)

        text_layout = QVBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        subtitle_label = QLabel(f"{count} clase{'s' if count != 1 else ''}")
        subtitle_label.setObjectName("CardSubtitle")
        text_layout.addWidget(title_label)
        text_layout.addWidget(subtitle_label)
        layout.addLayout(text_layout, 1)

        open_button = QPushButton("Abrir tema")
        open_button.clicked.connect(self.opened.emit)
        layout.addWidget(open_button)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        super().mousePressEvent(event)
        self.opened.emit()


class _LessonCard(QFrame):
    """Tarjeta de una clase/quiz dentro de la grilla de un tema."""

    opened = Signal()

    def __init__(self, index_label: str, title: str, completed: bool, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(120)
        apply_shadow(self, blur_radius=12, y_offset=3)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.addWidget(_index_label_widget(index_label))
        header.addStretch()
        status_badge = QLabel("Completado" if completed else "Pendiente")
        status_badge.setObjectName("BadgeSuccess" if completed else "BadgeWarning")
        header.addWidget(status_badge)
        layout.addLayout(header)

        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)
        layout.addStretch()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        super().mousePressEvent(event)
        self.opened.emit()


class CardsStudyView(QWidget):
    """
    Modo "Tarjetas": un índice de temas (como carpetas) que se abren
    para mostrar sus clases en una grilla de tarjetas con estado de
    completado, similar a plataformas de cursos tipo Teachable/Hotmart.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.course_service = CourseService()
        self.progress_service = ProgressService()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.current_course = None
        self._history: list[tuple[QWidget, str]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(24, 16, 24, 8)
        self.back_button = QPushButton("← Volver")
        self.back_button.clicked.connect(self._go_back)
        self.back_button.hide()
        header.addWidget(self.back_button)
        self.breadcrumb_label = QLabel()
        self.breadcrumb_label.setObjectName("SectionHeading")
        header.addWidget(self.breadcrumb_label)
        header.addStretch()
        header_widget = QWidget()
        header_widget.setLayout(header)
        layout.addWidget(header_widget)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        self.lesson_player = LessonPlayerWidget(self.progress_service, article_style=False)
        self.quiz_player = QuizPlayerWidget(self.progress_service)
        self.stack.addWidget(self.lesson_player)
        self.stack.addWidget(self.quiz_player)

    def load_course(self, course) -> None:
        self.current_course = course
        for widget, _ in self._history:
            if widget not in (self.lesson_player, self.quiz_player):
                self.stack.removeWidget(widget)
                widget.deleteLater()
        self._history.clear()
        self.back_button.hide()
        roots = self.course_service.build_tree(course.id)
        page = self._build_topic_list_page(roots)
        self._show_page(page, course.title, push_history=False)

    # --- Navegación ---

    def _show_page(self, widget: QWidget, breadcrumb: str, push_history: bool = True) -> None:
        current = self.stack.currentWidget()
        if push_history and current is not None:
            self._history.append((current, self.breadcrumb_label.text()))
        if self.stack.indexOf(widget) == -1:
            self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)
        self.breadcrumb_label.setText(breadcrumb)
        self.back_button.setVisible(bool(self._history))

    def _go_back(self) -> None:
        if not self._history:
            return
        leaving = self.stack.currentWidget()
        previous_widget, previous_breadcrumb = self._history.pop()
        self.stack.setCurrentWidget(previous_widget)
        self.breadcrumb_label.setText(previous_breadcrumb)
        self.back_button.setVisible(bool(self._history))
        if leaving not in (self.lesson_player, self.quiz_player, previous_widget):
            self.stack.removeWidget(leaving)
            leaving.deleteLater()

    # --- Construcción de páginas ---

    def _build_topic_list_page(self, nodes: list[TreeNode]) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 8, 24, 24)
        layout.setSpacing(12)

        if not nodes:
            empty = QLabel("Este curso todavía no tiene contenido.")
            empty.setObjectName("CardSubtitle")
            layout.addWidget(empty)

        for node in nodes:
            row = _TopicRow(node.section.title, _count_items(node))
            row.opened.connect(lambda n=node: self._open_node(n))
            layout.addWidget(row)

        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def _open_node(self, node: TreeNode) -> None:
        if node.children:
            page = self._build_topic_list_page(node.children)
        else:
            page = self._build_lesson_grid_page(node)
        self._show_page(page, node.section.title)

    def _build_lesson_grid_page(self, node: TreeNode) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 8, 24, 24)
        layout.setSpacing(16)

        heading = QLabel(f"Clases de «{node.section.title}»")
        heading.setObjectName("SectionHeading")
        layout.addWidget(heading)

        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setSpacing(14)

        columns = 4
        index = 0
        for lesson in node.lessons:
            completed = self._is_lesson_completed(lesson.id)
            card = _LessonCard(f"Clase {index + 1}", lesson.title, completed)
            card.opened.connect(lambda lid=lesson.id: self._open_lesson_detail(lid))
            grid.addWidget(card, index // columns, index % columns)
            index += 1

        for quiz in node.quizzes:
            passed = self._is_quiz_passed(quiz.id)
            card = _LessonCard("Quiz", quiz.title, passed)
            card.opened.connect(lambda qid=quiz.id: self._open_quiz_detail(qid))
            grid.addWidget(card, index // columns, index % columns)
            index += 1

        layout.addWidget(grid_widget)
        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def _is_lesson_completed(self, lesson_id: str) -> bool:
        record = self.progress_service.progress_repo.get_for_item(self.current_course.id, lesson_id)
        return bool(record and record.completed)

    def _is_quiz_passed(self, quiz_id: str) -> bool:
        record = self.progress_service.progress_repo.get_for_item(self.current_course.id, quiz_id)
        return bool(record and record.quiz_passed)

    def _open_lesson_detail(self, lesson_id: str) -> None:
        lesson = self.lesson_repo.find_by_id(lesson_id)
        if not lesson:
            return
        self.lesson_player.load_lesson(self.current_course.id, lesson)
        self._show_page(self.lesson_player, lesson.title)
        self.course_service.recalculate_course_progress(self.current_course.id)

    def _open_quiz_detail(self, quiz_id: str) -> None:
        quiz = self.quiz_repo.find_by_id(quiz_id)
        if not quiz:
            return
        self.quiz_player.load_quiz(self.current_course.id, quiz)
        self._show_page(self.quiz_player, quiz.title)
        self.course_service.recalculate_course_progress(self.current_course.id)
