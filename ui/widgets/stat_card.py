from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from utils.helpers import apply_shadow


class StatCard(QFrame):
    """Tarjeta compacta de una métrica (valor grande + etiqueta), usada en Inicio y Estadísticas."""

    def __init__(self, value: str, label: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setMinimumHeight(90)
        apply_shadow(self, blur_radius=14, y_offset=3)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        value_label = QLabel(value)
        value_label.setObjectName("StatValue")
        text_label = QLabel(label)
        text_label.setObjectName("StatLabel")
        layout.addWidget(value_label)
        layout.addWidget(text_label)
