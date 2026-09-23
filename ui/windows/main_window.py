from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config import config
from models.course import Course
from services.course_service import CourseService
from ui.views.course_editor_view import CourseEditorView
from ui.views.dashboard_view import DashboardView
from ui.views.library_view import LibraryView
from ui.views.player_view import PlayerView
from ui.theme import theme_manager
from ui.views.settings_view import SettingsView
from ui.views.stats_view import StatsView
from ui.views.trash_view import TrashView
from ui.widgets.sidebar import Sidebar
from ui.widgets.toast import notify


class MainWindow(QMainWindow):
    """
    Ventana principal de la aplicación. Orquesta la barra lateral, la
    barra superior y el área central con las distintas vistas
    (Dashboard, Biblioteca, Creador, Reproductor, Configuración).
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(config.APP_NAME)
        self.resize(1360, 860)
        self.course_service = CourseService()
        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigate.connect(self._navigate)
        root_layout.addWidget(self.sidebar)

        right_column = QVBoxLayout()
        right_column.setContentsMargins(0, 0, 0, 0)
        right_column.setSpacing(0)

        self.top_bar = self._build_top_bar()
        right_column.addWidget(self.top_bar)

        self.stack = QStackedWidget()
        right_column.addWidget(self.stack, 1)

        right_wrapper = QWidget()
        right_wrapper.setLayout(right_column)
        root_layout.addWidget(right_wrapper, 1)

        self.dashboard_view = DashboardView()
        self.library_view = LibraryView()
        self.course_editor_view = CourseEditorView()
        self.player_view = PlayerView()
        self.stats_view = StatsView()
        self.trash_view = TrashView()
        self.settings_view = SettingsView()

        for view in (
            self.dashboard_view,
            self.library_view,
            self.course_editor_view,
            self.player_view,
            self.stats_view,
            self.trash_view,
            self.settings_view,
        ):
            self.stack.addWidget(view)

        self.dashboard_view.course_opened.connect(self._open_course_in_player)
        self.library_view.course_opened.connect(self._open_course_in_player)
        self.library_view.create_course_requested.connect(self._create_course)

        self._navigate("dashboard")

    def _build_top_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(56)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(24, 0, 24, 0)

        self.top_bar_title = QLabel("Inicio")
        self.top_bar_title.setObjectName("TopBarTitle")
        layout.addWidget(self.top_bar_title)
        layout.addStretch()

        studio_button = QPushButton("Abrir en Modo Creador")
        studio_button.clicked.connect(self._open_current_course_in_creator)
        layout.addWidget(studio_button)
        self._studio_button = studio_button
        studio_button.hide()

        theme_button = QPushButton()
        theme_button.setObjectName("IconButton")
        theme_button.setFixedSize(34, 34)
        theme_button.setToolTip("Cambiar entre modo oscuro y claro")
        theme_button.clicked.connect(self._toggle_theme)
        layout.addWidget(theme_button)
        self._theme_button = theme_button
        self._refresh_theme_button_icon()

        return bar

    def _toggle_theme(self) -> None:
        theme_manager.toggle_theme()
        self._refresh_theme_button_icon()

    def _refresh_theme_button_icon(self) -> None:
        current_theme = theme_manager.get_current_theme()
        self._theme_button.setText("☀️" if current_theme == theme_manager.DARK else "🌙")

    # --- Navegación ---

    VIEW_TITLES = {
        "dashboard": "Inicio",
        "library": "Biblioteca",
        "creator": "Modo Creador",
        "player": "Reproductor",
        "stats": "Estadísticas",
        "trash": "Papelera",
        "settings": "Configuración",
    }

    def _navigate(self, key: str) -> None:
        view_map = {
            "dashboard": self.dashboard_view,
            "library": self.library_view,
            "creator": self.course_editor_view,
            "player": self.player_view,
            "stats": self.stats_view,
            "trash": self.trash_view,
            "settings": self.settings_view,
        }
        widget = view_map.get(key)
        if widget is None:
            return
        if key == "dashboard":
            self.dashboard_view.refresh()
        if key == "library":
            self.library_view.refresh()
        if key == "stats":
            self.stats_view.refresh()
        if key == "trash":
            self.trash_view.refresh()
        self.stack.setCurrentWidget(widget)
        self.top_bar_title.setText(self.VIEW_TITLES.get(key, ""))
        self.sidebar.set_active(key)
        self._studio_button.setVisible(key == "player")
        self._refresh_theme_button_icon()

    def _open_course_in_player(self, course: Course) -> None:
        self.player_view.load_course(course)
        self.stack.setCurrentWidget(self.player_view)
        self.top_bar_title.setText(f"Reproduciendo · {course.title}")
        self._studio_button.setVisible(True)
        self._current_course = course

    def _open_current_course_in_creator(self) -> None:
        course = getattr(self, "_current_course", None)
        if course:
            self.course_editor_view.load_course(course)
            self.stack.setCurrentWidget(self.course_editor_view)
            self.top_bar_title.setText(f"Modo Creador · {course.title}")
            self.sidebar.set_active("creator")

    def _create_course(self) -> None:
        title, ok = QInputDialog.getText(self, "Nuevo curso", "Título del curso:")
        if ok and title.strip():
            course = Course(title=title.strip())
            course_id = self.course_service.create_course(course)
            course.id = course_id
            self.library_view.refresh()
            self.course_editor_view.load_course(course)
            self.stack.setCurrentWidget(self.course_editor_view)
            self.top_bar_title.setText(f"Modo Creador · {course.title}")
            self.sidebar.set_active("creator")
            notify(f"Curso «{course.title}» creado", "success")
