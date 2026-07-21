from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton

from ui.theme.accents import lighten


class AccentSwatchButton(QAbstractButton):
    """
    Círculo de color seleccionable para elegir el acento de la app.

    Se pinta a mano (no con QSS) como dos mitades diagonales -- el
    color base y una variante más clara -- para que cada opción se
    distinga de un vistazo, con una marca de verificación cuando está
    seleccionada.
    """

    def __init__(self, accent_id: str, base_color: str, parent=None) -> None:
        super().__init__(parent)
        self.accent_id = accent_id
        self.base_color = QColor(base_color)
        self.light_color = QColor(lighten(base_color, 0.35))
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(44, 44)

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(2, 2, self.width() - 4, self.height() - 4)

        painter.setPen(Qt.NoPen)
        painter.setBrush(self.light_color)
        painter.drawPie(rect, 45 * 16, 180 * 16)
        painter.setBrush(self.base_color)
        painter.drawPie(rect, 225 * 16, 180 * 16)

        if self.isChecked():
            painter.setPen(QPen(QColor("#ffffff"), 2.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(rect.adjusted(1, 1, -1, -1))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#ffffff"))
            check_rect = QRectF(0, 0, 18, 18)
            check_rect.moveCenter(rect.center())
            painter.drawEllipse(check_rect)
            check_pen = QPen(self.base_color)
            check_pen.setWidthF(2.2)
            check_pen.setCapStyle(Qt.RoundCap)
            check_pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(check_pen)
            painter.drawLine(check_rect.left() + 4, check_rect.center().y(), check_rect.center().x() - 1, check_rect.bottom() - 4)
            painter.drawLine(check_rect.center().x() - 1, check_rect.bottom() - 4, check_rect.right() - 3, check_rect.top() + 4)

        painter.end()
