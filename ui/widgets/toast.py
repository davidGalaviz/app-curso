from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPropertyAnimation, QTimer
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QLabel, QWidget

_KIND_STYLES = {
    # (color de fondo, color de texto, icono)
    "success": ("#3ecf8e", "#0b1c14", "✓"),
    "error": ("#f2545b", "#2a0d0f", "✕"),
    "warning": ("#f5b544", "#2a1e05", "⚠"),
    "info": ("#4ea8de", "#08202e", "ℹ"),
}


class Toast(QLabel):
    """
    Notificación flotante no bloqueante. Aparece en la esquina inferior
    derecha de la ventana, con una breve animación de aparición y
    desaparición, y se cierra sola sin requerir interacción.
    """

    def __init__(self, message: str, kind: str, parent: QWidget) -> None:
        super().__init__(parent)
        bg_color, text_color, icon = _KIND_STYLES.get(kind, _KIND_STYLES["info"])
        self.setText(f"  {icon}   {message}  ")
        self.setStyleSheet(
            f"""
            QLabel {{
                background-color: {bg_color};
                color: {text_color};
                font-weight: 600;
                font-size: 13px;
                padding: 12px 20px;
                border-radius: 10px;
            }}
            """
        )
        self.setWindowFlags(self.windowFlags())
        self.adjustSize()

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)
        self._opacity_effect.setOpacity(0.0)
        self._animations: list[QPropertyAnimation] = []

    def show_animated(self, duration_ms: int = 2400) -> None:
        self.show()
        self.raise_()

        fade_in = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        fade_in.setDuration(200)
        fade_in.setStartValue(0.0)
        fade_in.setEndValue(1.0)
        fade_in.start(QPropertyAnimation.DeletionPolicy.KeepWhenStopped)
        self._animations.append(fade_in)

        QTimer.singleShot(duration_ms, self._fade_out)

    def _fade_out(self) -> None:
        fade_out = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        fade_out.setDuration(320)
        fade_out.setStartValue(1.0)
        fade_out.setEndValue(0.0)
        fade_out.finished.connect(self.deleteLater)
        fade_out.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
        self._animations.append(fade_out)


def notify(message: str, kind: str = "success", parent: Optional[QWidget] = None) -> None:
    """
    Muestra una notificación flotante (toast) sobre la ventana activa.

    Pensado para dar feedback inmediato y no intrusivo tras acciones
    como guardar, crear, renombrar, eliminar o completar una lección.
    `kind` puede ser "success", "error", "warning" o "info".
    """
    window = parent
    if window is None:
        app = QApplication.instance()
        window = app.activeWindow() if app else None
    if window is None:
        return

    toast = Toast(message, kind, window)
    margin = 24
    stack_offset = _next_stack_offset(window)
    x = window.width() - toast.width() - margin
    y = window.height() - toast.height() - margin - stack_offset
    toast.move(max(x, margin), max(y, margin))
    toast.show_animated()


_active_toasts: dict[int, int] = {}


def _next_stack_offset(window: QWidget) -> int:
    """Evita que varias notificaciones consecutivas se superpongan exactamente."""
    key = id(window)
    offset = _active_toasts.get(key, 0)
    _active_toasts[key] = 0 if offset >= 120 else offset + 56
    QTimer.singleShot(2800, lambda: _active_toasts.pop(key, None))
    return offset
