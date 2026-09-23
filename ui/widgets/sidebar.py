from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QPushButton, QSizePolicy, QVBoxLayout

from config import config


class Sidebar(QFrame):
    """
    Barra lateral moderna con navegación entre las secciones
    principales: Dashboard, Biblioteca, Crear Curso, Configuración.
    """

    navigate = Signal(str)  # emite el nombre de la vista destino

    NAV_ITEMS = [
        ("dashboard", "🏠  Inicio"),
        ("library", "📚  Biblioteca"),
        ("creator", "🛠️  Crear curso"),
        ("stats", "📊  Estadísticas"),
        ("trash", "🗑️  Papelera"),
        ("settings", "⚙️  Configuración"),
    ]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(config.SIDEBAR_WIDTH)
        self._buttons: dict[str, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 16)
        layout.setSpacing(2)

        logo = QLabel(f"🎓  {config.APP_NAME}")
        logo.setObjectName("SidebarLogo")
        layout.addWidget(logo)

        layout.addSpacing(12)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        for key, label in self.NAV_ITEMS:
            button = QPushButton(label)
            button.setObjectName("SidebarButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            button.setFixedHeight(40)
            button.clicked.connect(lambda _checked, k=key: self.navigate.emit(k))
            self._group.addButton(button)
            self._buttons[key] = button
            wrapper_layout = QVBoxLayout()
            wrapper_layout.setContentsMargins(12, 0, 12, 0)
            wrapper_layout.addWidget(button)
            layout.addLayout(wrapper_layout)

        layout.addStretch()

        self._buttons["dashboard"].setChecked(True)

    def set_active(self, key: str) -> None:
        button = self._buttons.get(key)
        if button:
            button.setChecked(True)
