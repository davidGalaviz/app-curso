from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from config import config
from database.connection import LocalConnection
from services.progress_service import ProgressService
from ui import study_mode
from ui.theme import theme_manager
from ui.theme.accents import ACCENT_PRESETS, lighten
from ui.widgets.accent_swatch import AccentSwatchButton
from ui.widgets.toast import notify


class SettingsView(QWidget):
    """Configuración general: meta diaria de estudio, tema visual, color de acento y almacenamiento local."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = ProgressService()
        self._swatch_buttons: dict[str, AccentSwatchButton] = {}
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

        # --- Modo claro/oscuro ---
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

        # --- Modo de estudio ---
        study_mode_heading = QLabel("Vista de estudio")
        study_mode_heading.setObjectName("SectionHeading")
        layout.addWidget(study_mode_heading)

        study_mode_hint = QLabel("Cómo se muestran los cursos al estudiarlos. También se puede cambiar desde dentro del curso.")
        study_mode_hint.setObjectName("CardSubtitle")
        layout.addWidget(study_mode_hint)

        study_mode_row = QHBoxLayout()
        self._study_mode_radios: dict[str, QRadioButton] = {}
        study_mode_group = QButtonGroup(self)
        current_study_mode = study_mode.get_mode()
        for mode in (study_mode.CARDS, study_mode.ARTICLE, study_mode.BLOCKS):
            radio = QRadioButton(study_mode.MODE_LABELS[mode])
            radio.setChecked(mode == current_study_mode)
            radio.toggled.connect(lambda checked, m=mode: checked and self._set_study_mode(m))
            study_mode_group.addButton(radio)
            study_mode_row.addWidget(radio)
            self._study_mode_radios[mode] = radio
        study_mode_row.addStretch()
        layout.addLayout(study_mode_row)

        # --- Color de acento ---
        accent_heading = QLabel("Color de acento")
        accent_heading.setObjectName("SectionHeading")
        layout.addWidget(accent_heading)

        accent_hint = QLabel("Se usa en botones, resaltados y barras de progreso.")
        accent_hint.setObjectName("CardSubtitle")
        layout.addWidget(accent_hint)

        accent_grid = QGridLayout()
        accent_grid.setSpacing(10)
        columns = 6
        current_accent = theme_manager.get_current_accent()

        for index, (preset_id, name, base_color) in enumerate(ACCENT_PRESETS):
            swatch = AccentSwatchButton(preset_id, base_color)
            swatch.setToolTip(name)
            swatch.setChecked(base_color.lower() == current_accent.lower())
            swatch.clicked.connect(lambda _checked=False, c=base_color: self._select_accent(c))
            self._swatch_buttons[preset_id] = swatch
            accent_grid.addWidget(swatch, index // columns, index % columns)

        self.custom_swatch = AccentSwatchButton("custom", current_accent)
        self.custom_swatch.setToolTip("Personalizado…")
        is_custom = not any(base.lower() == current_accent.lower() for _, _, base in ACCENT_PRESETS)
        self.custom_swatch.setChecked(is_custom)
        self.custom_swatch.clicked.connect(self._open_custom_color_picker)
        last_index = len(ACCENT_PRESETS)
        accent_grid.addWidget(self.custom_swatch, last_index // columns, last_index % columns)

        layout.addLayout(accent_grid)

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

    def _set_study_mode(self, mode: str) -> None:
        study_mode.set_mode(mode)
        notify(f"Vista de estudio: {study_mode.MODE_LABELS[mode].strip()}", "success")

    def _select_accent(self, hex_color: str) -> None:
        theme_manager.set_accent(hex_color)
        self._refresh_accent_selection(hex_color)
        notify("Color de acento actualizado", "success")

    def _open_custom_color_picker(self) -> None:
        initial = theme_manager.get_current_accent()
        color = QColorDialog.getColor(QColor(initial), self, "Elegir color de acento")
        if color.isValid():
            hex_color = color.name()
            self.custom_swatch.base_color = color
            self.custom_swatch.update()
            self._select_accent(hex_color)
        else:
            # El usuario canceló: no cambiar la selección visual.
            self._refresh_accent_selection(theme_manager.get_current_accent())

    def _refresh_accent_selection(self, current_accent: str) -> None:
        is_preset = False
        for preset_id, _name, base_color in ACCENT_PRESETS:
            button = self._swatch_buttons.get(preset_id)
            if button is None:
                continue
            matches = base_color.lower() == current_accent.lower()
            button.setChecked(matches)
            is_preset = is_preset or matches
        self.custom_swatch.setChecked(not is_preset)
        if not is_preset:
            self.custom_swatch.base_color = QColor(current_accent)
            self.custom_swatch.light_color = QColor(lighten(current_accent, 0.35))
            self.custom_swatch.update()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        current_theme = theme_manager.get_current_theme()
        self.dark_radio.blockSignals(True)
        self.light_radio.blockSignals(True)
        self.dark_radio.setChecked(current_theme == theme_manager.DARK)
        self.light_radio.setChecked(current_theme == theme_manager.LIGHT)
        self.dark_radio.blockSignals(False)
        self.light_radio.blockSignals(False)
        self._refresh_accent_selection(theme_manager.get_current_accent())

        current_study_mode = study_mode.get_mode()
        for mode, radio in self._study_mode_radios.items():
            radio.blockSignals(True)
            radio.setChecked(mode == current_study_mode)
            radio.blockSignals(False)
