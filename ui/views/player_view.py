from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from ui import study_mode
from ui.views.study_modes.article_view import ArticleStudyView
from ui.views.study_modes.blocks_view import BlocksStudyView
from ui.views.study_modes.cards_view import CardsStudyView


class PlayerView(QWidget):
    """
    Vista de consumo del curso (Modo Estudiante). Envuelve los tres
    modos de visualización disponibles -- Tarjetas, Artículo y Bloques
    -- y permite alternar entre ellos con un pequeño selector; la
    elección se recuerda para la próxima vez.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.current_course = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        switcher_row = QHBoxLayout()
        switcher_row.setContentsMargins(16, 10, 16, 0)
        switcher_row.addStretch()

        self._mode_buttons: dict[str, QPushButton] = {}
        group = QButtonGroup(self)
        group.setExclusive(True)
        for mode in (study_mode.CARDS, study_mode.ARTICLE, study_mode.BLOCKS):
            button = QPushButton(study_mode.MODE_LABELS[mode])
            button.setObjectName("SegmentedButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, m=mode: self._switch_mode(m))
            group.addButton(button)
            switcher_row.addWidget(button)
            self._mode_buttons[mode] = button

        switcher_widget = QWidget()
        switcher_widget.setLayout(switcher_row)
        layout.addWidget(switcher_widget)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        self.cards_view = CardsStudyView()
        self.article_view = ArticleStudyView()
        self.blocks_view = BlocksStudyView()
        self.stack.addWidget(self.cards_view)
        self.stack.addWidget(self.article_view)
        self.stack.addWidget(self.blocks_view)

        self._view_by_mode = {
            study_mode.CARDS: self.cards_view,
            study_mode.ARTICLE: self.article_view,
            study_mode.BLOCKS: self.blocks_view,
        }

    def load_course(self, course) -> None:
        self.current_course = course
        mode = study_mode.get_mode()
        self._mode_buttons[mode].setChecked(True)
        self._activate_mode(mode)

    def _switch_mode(self, mode: str) -> None:
        study_mode.set_mode(mode)
        self._activate_mode(mode)

    def _activate_mode(self, mode: str) -> None:
        view = self._view_by_mode[mode]
        self.stack.setCurrentWidget(view)
        if self.current_course is not None:
            view.load_course(self.current_course)
