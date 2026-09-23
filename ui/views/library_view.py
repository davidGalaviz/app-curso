from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.course_service import CourseService
from ui.dialogs.export_import import export_course_dialog, import_course_dialog
from ui.widgets.course_card import CourseCard


class LibraryView(QWidget):
    """Biblioteca de cursos: vista tipo tarjetas con búsqueda y filtros."""

    course_opened = Signal(object)  # Course
    create_course_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.course_service = CourseService()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        header = QHBoxLayout()
        title = QLabel("Biblioteca de cursos")
        title.setObjectName("TopBarTitle")
        header.addWidget(title)
        header.addStretch()

        import_button = QPushButton("⬆  Importar curso")
        import_button.clicked.connect(self._import_course)
        header.addWidget(import_button)

        new_course_button = QPushButton("＋ Nuevo curso")
        new_course_button.setObjectName("PrimaryButton")
        new_course_button.clicked.connect(self.create_course_requested.emit)
        header.addWidget(new_course_button)
        layout.addLayout(header)

        filters = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar cursos…")
        self.search_input.textChanged.connect(self._apply_filters)
        filters.addWidget(self.search_input, 1)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["Todos los estados", "No iniciado", "En progreso", "Completado"])
        self.status_filter.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.status_filter)

        self.level_filter = QComboBox()
        self.level_filter.addItems(["Todos los niveles", "Principiante", "Intermedio", "Avanzado"])
        self.level_filter.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.level_filter)

        layout.addLayout(filters)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll, 1)

        content = QWidget()
        scroll.setWidget(content)
        self.grid = QGridLayout(content)
        self.grid.setSpacing(18)

        self.refresh()

    def refresh(self) -> None:
        self._courses = self.course_service.list_courses()
        self._apply_filters()

    def _apply_filters(self) -> None:
        search_text = self.search_input.text().strip().lower()
        status_map = {
            "No iniciado": "not_started",
            "En progreso": "in_progress",
            "Completado": "completed",
        }
        level_map = {
            "Principiante": "beginner",
            "Intermedio": "intermediate",
            "Avanzado": "advanced",
        }
        status_filter = status_map.get(self.status_filter.currentText())
        level_filter = level_map.get(self.level_filter.currentText())

        filtered = []
        for course in self._courses:
            if search_text and search_text not in course.title.lower():
                continue
            if status_filter and course.status.value != status_filter:
                continue
            if level_filter and course.level.value != level_filter:
                continue
            filtered.append(course)

        self._render_grid(filtered)

    def _render_grid(self, courses) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not courses:
            empty_label = QLabel("No se encontraron cursos con esos filtros.")
            empty_label.setObjectName("CardSubtitle")
            self.grid.addWidget(empty_label, 0, 0)
            return

        columns = 3
        for index, course in enumerate(courses):
            card = CourseCard(course)
            card.clicked.connect(self.course_opened.emit)
            card.export_requested.connect(lambda c: export_course_dialog(self, c))
            self.grid.addWidget(card, index // columns, index % columns)

    def _import_course(self) -> None:
        imported_course = import_course_dialog(self)
        if imported_course is not None:
            self.refresh()
