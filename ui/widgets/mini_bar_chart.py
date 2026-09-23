from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget


class MiniBarChart(QWidget):
    """
    Gráfico de barras minimalista, pintado con QPainter (sin
    dependencias externas de graficación). Pensado para tendencias
    cortas, como minutos estudiados en los últimos 14 días.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._values: list[tuple[str, float]] = []  # (etiqueta corta, valor)
        self._bar_color = QColor("#7c6cf6")
        self._track_color = QColor(255, 255, 255, 25)
        self._text_color = QColor("#9298a9")
        self.setMinimumHeight(140)

    def set_data(self, values: list[tuple[str, float]], bar_color: str | None = None) -> None:
        self._values = values
        if bar_color:
            self._bar_color = QColor(bar_color)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        if not self._values:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        margin_bottom = 18
        chart_rect = QRectF(4, 4, self.width() - 8, self.height() - margin_bottom - 4)
        max_value = max((v for _, v in self._values), default=0) or 1

        bar_count = len(self._values)
        gap = 4
        bar_width = max((chart_rect.width() - gap * (bar_count - 1)) / bar_count, 2)

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)

        for index, (label, value) in enumerate(self._values):
            x = chart_rect.left() + index * (bar_width + gap)
            bar_height = chart_rect.height() * (value / max_value) if max_value else 0
            bar_height = max(bar_height, 2)

            track_rect = QRectF(x, chart_rect.top(), bar_width, chart_rect.height())
            painter.setPen(Qt.NoPen)
            painter.setBrush(self._track_color)
            painter.drawRoundedRect(track_rect, 3, 3)

            bar_rect = QRectF(x, chart_rect.bottom() - bar_height, bar_width, bar_height)
            painter.setBrush(self._bar_color)
            painter.drawRoundedRect(bar_rect, 3, 3)

            if bar_count <= 14:
                painter.setPen(self._text_color)
                painter.drawText(
                    QRectF(x - 10, chart_rect.bottom() + 2, bar_width + 20, margin_bottom - 2),
                    Qt.AlignHCenter | Qt.AlignTop,
                    label,
                )

        painter.end()
