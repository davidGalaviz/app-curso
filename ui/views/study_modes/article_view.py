from __future__ import annotations

from PySide6.QtWidgets import QLabel, QSplitter, QStackedWidget, QVBoxLayout, QWidget

from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from services.course_service import CourseService
from services.progress_service import ProgressService
from ui.widgets.lesson_player_widget import LessonPlayerWidget
from ui.widgets.quiz_player_widget import QuizPlayerWidget
from ui.widgets.study_sidebar import StudySidebarTree


class ArticleStudyView(QWidget):
    """
    Modo "Artículo": misma navegación por árbol que el modo Bloques,
    pero el contenido se presenta como un documento fluido -- sin
    tarjetas ni sombras alrededor de cada bloque, con más aire entre
    párrafos e imágenes, y el botón de completada como un ícono
    discreto en vez de un botón grande.

    (Nota: no concatena todas las lecciones del curso en una sola
    página larga -- cada lección se abre en el mismo panel al hacer
    clic en el árbol, igual que en Bloques. Cargar de una sola vez
    todos los videos/PDFs del curso sería muy pesado.)
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.course_service = CourseService()
        self.progress_service = ProgressService()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.current_course = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter()
        layout.addWidget(splitter)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 12, 16)
        self.course_title_label = QLabel("Curso")
        self.course_title_label.setObjectName("SectionHeading")
        left_layout.addWidget(self.course_title_label)

        self.tree = StudySidebarTree()
        left_layout.addWidget(self.tree, 1)
        splitter.addWidget(left_panel)

        self.stack = QStackedWidget()
        self.lesson_player = LessonPlayerWidget(self.progress_service, article_style=True)
        self.quiz_player = QuizPlayerWidget(self.progress_service)
        self.stack.addWidget(self.lesson_player)
        self.stack.addWidget(self.quiz_player)
        splitter.addWidget(self.stack)
        splitter.setSizes([280, 820])

        self.tree.lesson_selected.connect(self._open_lesson)
        self.tree.quiz_selected.connect(self._open_quiz)

    def load_course(self, course) -> None:
        self.current_course = course
        self.course_title_label.setText(course.title)
        roots = self.course_service.build_tree(course.id)
        self.tree.load_course(course.id, roots)

    def _open_lesson(self, lesson_id: str) -> None:
        lesson = self.lesson_repo.find_by_id(lesson_id)
        if lesson:
            self.lesson_player.load_lesson(self.current_course.id, lesson)
            self.stack.setCurrentWidget(self.lesson_player)
            self.course_service.recalculate_course_progress(self.current_course.id)

    def _open_quiz(self, quiz_id: str) -> None:
        quiz = self.quiz_repo.find_by_id(quiz_id)
        if quiz:
            self.quiz_player.load_quiz(self.current_course.id, quiz)
            self.stack.setCurrentWidget(self.quiz_player)
            self.course_service.recalculate_course_progress(self.current_course.id)
