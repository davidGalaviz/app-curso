from __future__ import annotations

from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QRadioButton, QSpinBox, QVBoxLayout, QWidget

from config import config
from database.connection import LocalConnection
from services.progress_service import ProgressService
from ui.theme import theme_manager
from ui.widgets.toast import notify


class SettingsView(QWidget):
    """Configuración general: meta diaria de estudio, tema visual y estado del almacenamiento local."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = ProgressService()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(22)

        title = QLabel("Configuración")
        title.setObjectName("TopBarTitle")
        layout.addWidget(title)

        # --- Meta diaria ---
        goal_heading = QLabel("Meta de estudio")
        goal_heading.setObjectName("SectionHeading")
        layout.addWidget(goal_heading)

        goal_row = QHBoxLayout()
        goal_row.addWidget(QLabel("Minutos por día:"))
        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(5, 600)
        self.goal_spin.setValue(self.progress_service.get_daily_goal_minutes())
        self.goal_spin.valueChanged.connect(self._on_goal_changed)
        goal_row.addWidget(self.goal_spin)
        goal_row.addStretch()
        layout.addLayout(goal_row)

        # --- Apariencia ---
        appearance_heading = QLabel("Apariencia")
        appearance_heading.setObjectName("SectionHeading")
        layout.addWidget(appearance_heading)

        theme_row = QHBoxLayout()
        self.dark_radio = QRadioButton("🌙  Oscuro")
        self.light_radio = QRadioButton("☀️  Claro")
        theme_group = QButtonGroup(self)
        theme_group.addButton(self.dark_radio)
        theme_group.addButton(self.light_radio)

        current_theme = theme_manager.get_current_theme()
        self.dark_radio.setChecked(current_theme == theme_manager.DARK)
        self.light_radio.setChecked(current_theme == theme_manager.LIGHT)

        self.dark_radio.toggled.connect(lambda checked: checked and self._set_theme(theme_manager.DARK))
        self.light_radio.toggled.connect(lambda checked: checked and self._set_theme(theme_manager.LIGHT))

        theme_row.addWidget(self.dark_radio)
        theme_row.addWidget(self.light_radio)
        theme_row.addStretch()
        layout.addLayout(theme_row)

        # --- Almacenamiento ---
        storage_heading = QLabel("Almacenamiento")
        storage_heading.setObjectName("SectionHeading")
        layout.addWidget(storage_heading)

        storage_row = QHBoxLayout()
        status = "Listo" if LocalConnection.instance().is_connected else "Sin inicializar"
        storage_row.addWidget(QLabel(f"Datos guardados en: {config.DATA_DIR}  ·  {status}"))
        storage_row.addStretch()
        layout.addLayout(storage_row)

        layout.addStretch()

    def _on_goal_changed(self, minutes: int) -> None:
        self.progress_service.set_daily_goal_minutes(minutes)
        notify(f"Meta diaria actualizada a {minutes} min", "success")

    def _set_theme(self, theme: str) -> None:
        theme_manager.set_theme(theme)
        label = "oscuro" if theme == theme_manager.DARK else "claro"
        notify(f"Tema {label} activado", "success")

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        current_theme = theme_manager.get_current_theme()
        self.dark_radio.blockSignals(True)
        self.light_radio.blockSignals(True)
        self.dark_radio.setChecked(current_theme == theme_manager.DARK)
        self.light_radio.setChecked(current_theme == theme_manager.LIGHT)
        self.dark_radio.blockSignals(False)
        self.light_radio.blockSignals(False)
