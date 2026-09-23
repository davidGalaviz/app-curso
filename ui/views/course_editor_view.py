from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


from models.course import Course, CourseLevel
from services.course_service import CourseService
from ui.dialogs.export_import import export_course_dialog, export_node_dialog
from ui.views.lesson_editor_view import LessonEditorView
from ui.views.quiz_editor_view import QuizEditorView
from ui.widgets.toast import notify
from ui.widgets.tree_explorer import CourseTreeExplorer


class CourseInfoPanel(QWidget):
    """Formulario de metadatos del curso (portada, categoría, nivel, etc.)."""

    def __init__(self, on_save, parent=None) -> None:
        super().__init__(parent)
        self.course: Optional[Course] = None
        self._on_save = on_save
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Título del curso"))
        self.title_input = QLineEdit()
        layout.addWidget(self.title_input)

        layout.addWidget(QLabel("Descripción"))
        self.description_input = QPlainTextEdit()
        self.description_input.setFixedHeight(90)
        layout.addWidget(self.description_input)

        row = QHBoxLayout()
        category_col = QVBoxLayout()
        category_col.addWidget(QLabel("Categoría"))
        self.category_input = QLineEdit()
        category_col.addWidget(self.category_input)
        row.addLayout(category_col)

        level_col = QVBoxLayout()
        level_col.addWidget(QLabel("Nivel"))
        self.level_combo = QComboBox()
        self.level_combo.addItem("Principiante", CourseLevel.BEGINNER)
        self.level_combo.addItem("Intermedio", CourseLevel.INTERMEDIATE)
        self.level_combo.addItem("Avanzado", CourseLevel.ADVANCED)
        level_col.addWidget(self.level_combo)
        row.addLayout(level_col)
        layout.addLayout(row)

        cover_row = QHBoxLayout()
        self.cover_path_input = QLineEdit()
        self.cover_path_input.setReadOnly(True)
        self.cover_path_input.setPlaceholderText("Ninguna portada seleccionada")
        cover_button = QPushButton("Seleccionar portada…")
        cover_button.clicked.connect(self._pick_cover)
        cover_row.addWidget(self.cover_path_input, 1)
        cover_row.addWidget(cover_button)
        layout.addLayout(cover_row)

        save_button = QPushButton("Guardar información del curso")
        save_button.setObjectName("PrimaryButton")
        save_button.clicked.connect(self._save)
        layout.addWidget(save_button)

        layout.addStretch()

    def _pick_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen de portada", filter="Imágenes (*.png *.jpg *.jpeg *.webp)")
        if path:
            self.cover_path_input.setText(path)

    def load_course(self, course: Course) -> None:
        self.course = course
        self.title_input.setText(course.title)
        self.description_input.setPlainText(course.description)
        self.category_input.setText(course.category)
        self.cover_path_input.setText(course.cover_path or "")
        index = self.level_combo.findData(course.level)
        if index >= 0:
            self.level_combo.setCurrentIndex(index)

    def _save(self) -> None:
        if not self.course:
            return
        self.course.title = self.title_input.text().strip() or "Curso sin título"
        self.course.description = self.description_input.toPlainText()
        self.course.category = self.category_input.text().strip() or "General"
        self.course.cover_path = self.cover_path_input.text() or None
        self.course.level = self.level_combo.currentData()
        self._on_save(self.course)


class CourseEditorView(QWidget):
    """
    Vista del Modo Creador: panel lateral tipo explorador + área de
    edición (información del curso, editor de lecciones, editor de
    quizzes) según lo que se seleccione en el árbol.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.course_service = CourseService()
        self.current_course: Optional[Course] = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter()
        layout.addWidget(splitter)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 12, 16)
        left_layout.setSpacing(10)

        self.course_title_label = QLabel("Selecciona un curso")
        self.course_title_label.setObjectName("SectionHeading")
        left_layout.addWidget(self.course_title_label)

        info_button = QPushButton("⚙️ Información del curso")
        info_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.info_panel))
        left_layout.addWidget(info_button)

        export_button = QPushButton("⬇  Exportar este curso")
        export_button.clicked.connect(self._export_current_course)
        left_layout.addWidget(export_button)

        self.tree = CourseTreeExplorer()
        left_layout.addWidget(self.tree, 1)

        splitter.addWidget(left_panel)

        self.stack = QStackedWidget()
        self.info_panel = CourseInfoPanel(on_save=self._on_course_info_saved)
        self.lesson_editor = LessonEditorView()
        self.quiz_editor = QuizEditorView()
        self.stack.addWidget(self.info_panel)
        self.stack.addWidget(self.lesson_editor)
        self.stack.addWidget(self.quiz_editor)
        splitter.addWidget(self.stack)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([320, 760])

        self._wire_tree_signals()

    def _wire_tree_signals(self) -> None:
        self.tree.section_selected.connect(self._on_section_selected)
        self.tree.lesson_selected.connect(self._on_lesson_selected)
        self.tree.quiz_selected.connect(self._on_quiz_selected)
        self.tree.create_section_requested.connect(self._create_section)
        self.tree.create_lesson_requested.connect(self._create_lesson)
        self.tree.create_quiz_requested.connect(self._create_quiz)
        self.tree.rename_requested.connect(self._rename_node)
        self.tree.duplicate_requested.connect(self._duplicate_node)
        self.tree.delete_requested.connect(self._delete_node)
        self.tree.reorder_requested.connect(self._reorder_nodes)
        self.tree.export_node_requested.connect(self._export_node)

    # --- Carga de curso ---

    def load_course(self, course: Course) -> None:
        self.current_course = course
        self.course_title_label.setText(course.title)
        self.info_panel.load_course(course)
        self._refresh_tree()
        self.stack.setCurrentWidget(self.info_panel)

    def _refresh_tree(self) -> None:
        if not self.current_course:
            return
        roots = self.course_service.build_tree(self.current_course.id)
        self.tree.load_course(self.current_course.id, roots)

    # --- Selección ---

    def _on_section_selected(self, section_id: str) -> None:
        pass  # Las secciones no tienen editor propio; solo agrupan contenido.

    def _on_lesson_selected(self, lesson_id: str) -> None:
        lesson = self.course_service.lesson_repo.find_by_id(lesson_id)
        if lesson:
            self.lesson_editor.load_lesson(lesson)
            self.stack.setCurrentWidget(self.lesson_editor)

    def _on_quiz_selected(self, quiz_id: str) -> None:
        quiz = self.course_service.quiz_repo.find_by_id(quiz_id)
        if quiz:
            self.quiz_editor.load_quiz(quiz)
            self.stack.setCurrentWidget(self.quiz_editor)

    # --- Creación ---

    def _create_section(self, parent_id: Optional[str]) -> None:
        if not self.current_course:
            return
        title, ok = QInputDialog.getText(self, "Nueva sección", "Nombre de la sección:")
        if ok and title.strip():
            self.course_service.add_section(self.current_course.id, parent_id, title.strip())
            self._refresh_tree()
            notify(f"Sección «{title.strip()}» creada", "success")

    def _create_lesson(self, section_id: str) -> None:
        if not self.current_course:
            return
        title, ok = QInputDialog.getText(self, "Nueva lección", "Título de la lección:")
        if ok and title.strip():
            self.course_service.add_lesson(self.current_course.id, section_id, title.strip())
            self._refresh_tree()
            notify(f"Lección «{title.strip()}» creada", "success")

    def _create_quiz(self, section_id: str) -> None:
        if not self.current_course:
            return
        title, ok = QInputDialog.getText(self, "Nuevo quiz", "Título del quiz:")
        if ok and title.strip():
            self.course_service.add_quiz(self.current_course.id, section_id, title.strip())
            self._refresh_tree()
            notify(f"Quiz «{title.strip()}» creado", "success")

    # --- Renombrar / duplicar / eliminar ---

    def _rename_node(self, node_type: str, item_id: str, current_title: str) -> None:
        title, ok = QInputDialog.getText(self, "Renombrar", "Nuevo nombre:", text=current_title)
        if not (ok and title.strip()):
            return
        repo = self._repo_for(node_type)
        repo.update(item_id, {"title": title.strip()})
        self._refresh_tree()
        notify("Renombrado correctamente", "success")

    def _duplicate_node(self, node_type: str, item_id: str) -> None:
        if node_type == "lesson":
            lesson = self.course_service.lesson_repo.find_by_id(item_id)
            if lesson:
                self.course_service.duplicate_lesson(lesson)
        elif node_type == "quiz":
            quiz = self.course_service.quiz_repo.find_by_id(item_id)
            if quiz:
                quiz.id = None
                quiz.title = f"{quiz.title} (copia)"
                quiz.order = self.course_service.quiz_repo.next_order(quiz.section_id)
                self.course_service.quiz_repo.insert(quiz)
        elif node_type == "section" and self.current_course:
            section = self.course_service.section_repo.find_by_id(item_id)
            if section:
                self.course_service.add_section(self.current_course.id, section.parent_id, f"{section.title} (copia)")
        self._refresh_tree()
        notify("Duplicado correctamente", "success")

    def _delete_node(self, node_type: str, item_id: str) -> None:
        confirm = QMessageBox.question(
            self, "Mover a la papelera", "Se moverá a la papelera y podrás restaurarlo después. ¿Continuar?"
        )
        if confirm != QMessageBox.Yes:
            return
        if node_type == "section" and self.current_course:
            self.course_service.soft_delete_section(self.current_course.id, item_id)
        else:
            self._repo_for(node_type).soft_delete(item_id)
        self._refresh_tree()
        notify("Movido a la papelera", "info")

    def _reorder_nodes(self, updates: list[tuple]) -> None:
        for node_type, item_id, new_order, new_parent_id in updates:
            if node_type == "section":
                self.course_service.section_repo.move(item_id, new_parent_id, new_order)
            else:
                self._repo_for(node_type).update(item_id, {"order": new_order})

    def _repo_for(self, node_type: str):
        return {
            "section": self.course_service.section_repo,
            "lesson": self.course_service.lesson_repo,
            "quiz": self.course_service.quiz_repo,
        }[node_type]

    # --- Guardado info curso ---

    def _on_course_info_saved(self, course: Course) -> None:
        self.course_service.update_course(course)
        self.course_title_label.setText(course.title)
        notify("Información del curso guardada", "success")

    # --- Exportar ---

    def _export_current_course(self) -> None:
        if self.current_course is not None:
            export_course_dialog(self, self.current_course)

    def _export_node(self, node_type: str, item_id: str) -> None:
        if node_type == "section":
            section = self.course_service.section_repo.find_by_id(item_id)
            if section:
                export_node_dialog(self, "section", item_id, section.title)
        elif node_type == "lesson":
            lesson = self.course_service.lesson_repo.find_by_id(item_id)
            if lesson:
                export_node_dialog(self, "lesson", item_id, lesson.title)
