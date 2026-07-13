from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

from config import config
from database.connection import MongoConnection
from services.progress_service import ProgressService


class SettingsView(QWidget):
    """Configuración general: meta diaria de estudio y estado de la conexión a MongoDB."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = ProgressService()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(18)

        title = QLabel("Configuración")
        title.setObjectName("TopBarTitle")
        layout.addWidget(title)

        goal_row = QHBoxLayout()
        goal_row.addWidget(QLabel("Meta diaria de estudio (minutos):"))
        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(5, 600)
        self.goal_spin.setValue(self.progress_service.get_daily_goal_minutes())
        self.goal_spin.valueChanged.connect(self.progress_service.set_daily_goal_minutes)
        goal_row.addWidget(self.goal_spin)
        goal_row.addStretch()
        layout.addLayout(goal_row)

        connection_row = QHBoxLayout()
        status = "Conectado" if MongoConnection.instance().is_connected else "Sin conexión"
        connection_row.addWidget(QLabel(f"MongoDB ({config.MONGO_URI}): {status}"))
        connection_row.addStretch()
        layout.addLayout(connection_row)

        layout.addStretch()
