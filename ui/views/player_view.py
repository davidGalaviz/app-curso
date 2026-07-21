from __future__ import annotations

import shutil
import time
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


from database.repositories.lesson_repository import LessonRepository
from database.repositories.quiz_repository import QuizRepository
from models.lesson import BlockType, Lesson
from models.progress import ItemType
from services.course_service import CourseService
from services.media_service import MediaService
from services.progress_service import ProgressService
from services.quiz_service import QuizService
from ui.widgets.pdf_viewer_widget import PdfViewerWidget
from ui.widgets.quiz_widgets import QuestionAnswerWidget
from ui.widgets.toast import notify
from ui.widgets.tree_explorer import CourseTreeExplorer
from ui.widgets.video_player_widget import VideoPlayerWidget
from utils.helpers import apply_shadow


class LessonPlayerWidget(QWidget):
    """Renderiza una lección en modo lectura/consumo, bloque por bloque."""

    def __init__(self, progress_service: ProgressService, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = progress_service
        self.lesson: Optional[Lesson] = None
        self._session_start = 0.0
        self._is_completed = False
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setObjectName("TopBarTitle")
        header.addWidget(self.title_label)
        header.addStretch()
        self.complete_button = QPushButton("Marcar como completada ✓")
        self.complete_button.setObjectName("PrimaryButton")
        self.complete_button.clicked.connect(self._toggle_completed)
        header.addWidget(self.complete_button)

        header_widget = QWidget()
        header_widget.setLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(4, 4, 4, 24)
        self.content_layout.setSpacing(16)
        scroll.setWidget(self.content_widget)

        wrapper = QVBoxLayout()
        wrapper.setContentsMargins(24, 20, 24, 20)
        wrapper.setSpacing(14)
        wrapper.addWidget(header_widget)
        wrapper.addWidget(scroll, 1)
        outer.addLayout(wrapper)

    def load_lesson(self, course_id: str, lesson: Lesson) -> None:
        self._flush_time_spent()
        self.course_id = course_id
        self.lesson = lesson
        self._session_start = time.monotonic()
        self.title_label.setText(lesson.title)
        self._refresh_complete_button()

        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if lesson.description:
            description = QLabel(lesson.description)
            description.setObjectName("CardSubtitle")
            description.setWordWrap(True)
            self.content_layout.addWidget(description)

        for block in sorted(lesson.blocks, key=lambda b: b.order):
            self.content_layout.addWidget(self._render_block(block))
        self.content_layout.addStretch()

    def _render_block(self, block) -> QWidget:
        card = QFrame()
        card.setObjectName("Card")
        apply_shadow(card, blur_radius=10, y_offset=2)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)

        if block.type == BlockType.TEXT:
            viewer = QTextBrowser()
            viewer.setHtml(block.data.get("html", ""))
            viewer.setFixedHeight(int(block.data.get("height", 200)))
            layout.addWidget(viewer)

        elif block.type == BlockType.VIDEO:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                player = VideoPlayerWidget()
                start_position = 0.0
                progress = self.progress_service.progress_repo.get_for_item(self.course_id, self.lesson.id)
                if progress:
                    start_position = progress.video_position_seconds
                player.position_changed_seconds.connect(
                    lambda seconds: self.progress_service.save_video_position(self.course_id, self.lesson.id, seconds)
                )
                layout.addWidget(player)
                player.load(path, start_position)

        elif block.type == BlockType.PDF:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                filename = block.data.get("filename") or MediaService.get_filename(path)

                header = QHBoxLayout()
                icon_label = QLabel("📄")
                icon_label.setStyleSheet("font-size: 20px;")
                header.addWidget(icon_label)

                title_label = QLabel(filename)
                title_label.setObjectName("CardTitle")
                header.addWidget(title_label, 1)

                download_button = QPushButton("⬇  Descargar")
                download_button.clicked.connect(lambda _checked=False, p=path, n=filename: self._download_file(p, n))
                header.addWidget(download_button)
                layout.addLayout(header)

                pdf_viewer = PdfViewerWidget()
                pdf_viewer.setMinimumHeight(500)
                pdf_viewer.load(path)
                layout.addWidget(pdf_viewer)

        elif block.type == BlockType.IMAGE:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                from PySide6.QtGui import QPixmap
                from PySide6.QtCore import Qt

                image_label = QLabel()
                pixmap = QPixmap(path)
                image_label.setPixmap(pixmap.scaledToWidth(760, Qt.SmoothTransformation))
                layout.addWidget(image_label)

        elif block.type == BlockType.FILE:
            path = block.data.get("path", "")
            filename = block.data.get("filename", path)
            row = QHBoxLayout()
            row.addWidget(QLabel(f"📎 {filename}"))
            open_button = QPushButton("Abrir archivo")
            open_button.clicked.connect(lambda: self._open_attachment(path))
            row.addWidget(open_button)
            row.addStretch()
            layout.addLayout(row)

        elif block.type == BlockType.CODE:
            code_view = QTextBrowser()
            code_view.setPlainText(block.data.get("code", ""))
            code_view.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace;")
            code_view.setFixedHeight(180)
            layout.addWidget(code_view)

        elif block.type == BlockType.LINK:
            url = block.data.get("url", "")
            label = block.data.get("label") or url
            link_label = QLabel(f'<a href="{url}" style="color:#7c6cf6;">{label}</a>')
            link_label.setOpenExternalLinks(True)
            layout.addWidget(link_label)

        elif block.type == BlockType.NOTE:
            note_label = QLabel(block.data.get("text", ""))
            note_label.setWordWrap(True)
            note_label.setStyleSheet("background-color: rgba(245,181,68,0.1); border-left: 3px solid #f5b544; padding: 10px;")
            layout.addWidget(note_label)

        elif block.type == BlockType.LIST:
            items = block.data.get("items", [])
            ordered = block.data.get("ordered", False)
            html_items = "".join(f"<li>{item}</li>" for item in items)
            tag = "ol" if ordered else "ul"
            list_label = QLabel(f"<{tag}>{html_items}</{tag}>")
            list_label.setWordWrap(True)
            layout.addWidget(list_label)

        return card

    def _missing_file_label(self, path: str) -> QLabel:
        label = QLabel(f"⚠️ Archivo no encontrado en la ruta original:\n{path}")
        label.setObjectName("BadgeDanger")
        label.setWordWrap(True)
        return label

    def _open_attachment(self, path: str) -> None:
        try:
            MediaService.open_with_default_app(path)
        except FileNotFoundError as exc:
            QMessageBox.warning(self, "Archivo no encontrado", str(exc))

    def _download_file(self, path: str, filename: str) -> None:
        if not MediaService.file_exists(path):
            notify("El archivo original ya no existe en esa ruta", "error")
            return
        destination, _ = QFileDialog.getSaveFileName(self, "Guardar como…", filename)
        if not destination:
            return
        try:
            shutil.copy2(path, destination)
            notify(f"«{filename}» descargado", "success")
        except OSError as exc:
            notify(f"No se pudo descargar el archivo: {exc}", "error")

    def _toggle_completed(self) -> None:
        if not self.lesson:
            return
        new_state = not self._is_completed
        self.progress_service.mark_lesson_completed(self.course_id, self.lesson.id, new_state)
        self._is_completed = new_state
        self._apply_complete_button_style()
        notify(
            "Lección marcada como completada" if new_state else "Se quitó la marca de completada",
            "success" if new_state else "info",
        )

    def _refresh_complete_button(self) -> None:
        if not self.lesson:
            return
        record = self.progress_service.progress_repo.get_for_item(self.course_id, self.lesson.id)
        self._is_completed = bool(record and record.completed)
        self._apply_complete_button_style()

    def _apply_complete_button_style(self) -> None:
        if self._is_completed:
            self.complete_button.setText("✓ Completada (clic para desmarcar)")
            self.complete_button.setObjectName("")
        else:
            self.complete_button.setText("Marcar como completada ✓")
            self.complete_button.setObjectName("PrimaryButton")
        # Reaplica la hoja de estilos al botón tras cambiar su objectName.
        self.complete_button.style().unpolish(self.complete_button)
        self.complete_button.style().polish(self.complete_button)

    def _flush_time_spent(self) -> None:
        if self.lesson and self._session_start:
            elapsed = time.monotonic() - self._session_start
            if elapsed > 1:
                self.progress_service.add_time_spent(self.course_id, self.lesson.id, ItemType.LESSON, elapsed)


class QuizPlayerWidget(QWidget):
    """Presenta un quiz al estudiante y califica su intento."""

    def __init__(self, progress_service: ProgressService, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = progress_service
        self.quiz = None
        self.course_id = None
        self._answer_widgets: list[QuestionAnswerWidget] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        self.title_label = QLabel()
        self.title_label.setObjectName("TopBarTitle")
        layout.addWidget(self.title_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.questions_widget = QWidget()
        self.questions_layout = QVBoxLayout(self.questions_widget)
        self.questions_layout.setSpacing(14)
        scroll.setWidget(self.questions_widget)
        layout.addWidget(scroll, 1)

        self.submit_button = QPushButton("Enviar respuestas")
        self.submit_button.setObjectName("PrimaryButton")
        self.submit_button.clicked.connect(self._submit)
        layout.addWidget(self.submit_button)

        self.result_label = QLabel()
        self.result_label.setObjectName("CardSubtitle")
        layout.addWidget(self.result_label)

    def load_quiz(self, course_id: str, quiz) -> None:
        self.course_id = course_id
        self.quiz = quiz
        self.title_label.setText(quiz.title)
        self.result_label.setText("")

        while self.questions_layout.count():
            item = self.questions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._answer_widgets.clear()

        for index, question in enumerate(sorted(quiz.questions, key=lambda q: q.order), start=1):
            widget = QuestionAnswerWidget(question, index)
            self._answer_widgets.append(widget)
            self.questions_layout.addWidget(widget)

    def _submit(self) -> None:
        if not self.quiz:
            return
        answers = {w.question.question_id: w.get_answer() for w in self._answer_widgets}
        result = QuizService.grade_quiz(self.quiz, answers)
        self.progress_service.record_quiz_attempt(self.course_id, self.quiz.id, result.score_percent, result.passed)

        status = "✅ Aprobado" if result.passed else "❌ No aprobado"
        self.result_label.setText(
            f"{status} · Puntaje: {result.score_percent}% "
            f"({result.correct_count}/{result.total_count} correctas)"
        )
        notify(
            f"Quiz enviado · {result.score_percent}%",
            "success" if result.passed else "warning",
        )


class PlayerView(QWidget):
    """
    Vista de consumo del curso (Modo Estudiante): árbol de navegación
    a la izquierda y contenido (lección o quiz) a la derecha.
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

        self.tree = CourseTreeExplorer()
        self.tree.setDragDropMode(CourseTreeExplorer.NoDragDrop)
        self.tree.setContextMenuPolicy(Qt.PreventContextMenu)
        left_layout.addWidget(self.tree, 1)
        splitter.addWidget(left_panel)

        self.stack = QStackedWidget()
        self.lesson_player = LessonPlayerWidget(self.progress_service)
        self.quiz_player = QuizPlayerWidget(self.progress_service)
        self.stack.addWidget(self.lesson_player)
        self.stack.addWidget(self.quiz_player)
        splitter.addWidget(self.stack)
        splitter.setSizes([300, 780])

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
