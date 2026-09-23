from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
)

from config import config
from models.course import Course
from utils.helpers import apply_shadow, truncate


class CourseCard(QFrame):
    """Tarjeta visual de curso usada en la Biblioteca y el Dashboard."""

    clicked = Signal(object)  # emite el Course
    export_requested = Signal(object)  # emite el Course

    def __init__(self, course: Course, parent=None) -> None:
        super().__init__(parent)
        self.course = course
        self.setObjectName("Card")
        self.setMinimumSize(config.CARD_MIN_WIDTH, config.CARD_MIN_HEIGHT)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        apply_shadow(self, blur_radius=18, y_offset=4)
        self._build_ui()

    def _show_context_menu(self, position) -> None:
        menu = QMenu(self)
        menu.addAction("⬇  Exportar curso…", lambda: self.export_requested.emit(self.course))
        menu.exec(self.mapToGlobal(position))

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        cover = QLabel()
        cover.setObjectName("CourseCover")
        cover.setFixedHeight(110)
        cover.setAlignment(Qt.AlignCenter)
        pixmap = None
        if self.course.cover_path:
            candidate = QPixmap(self.course.cover_path)
            if not candidate.isNull():
                pixmap = candidate
        if pixmap:
            cover.setPixmap(
                pixmap.scaled(400, 110, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            )
        else:
            cover.setText("📘")
        layout.addWidget(cover)

        header_row = QHBoxLayout()
        title = QLabel(truncate(self.course.title, 42))
        title.setObjectName("CardTitle")
        title.setWordWrap(True)
        header_row.addWidget(title)
        layout.addLayout(header_row)

        if self.course.description:
            subtitle = QLabel(truncate(self.course.description, 80))
            subtitle.setObjectName("CardSubtitle")
            subtitle.setWordWrap(True)
            layout.addWidget(subtitle)

        badges_row = QHBoxLayout()
        badges_row.setSpacing(6)
        badges_row.addWidget(self._make_badge(self.course.category, "Info"))
        badges_row.addWidget(self._make_level_badge())
        badges_row.addStretch()
        layout.addLayout(badges_row)

        layout.addStretch()

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setValue(int(self.course.progress_percent))
        progress.setTextVisible(False)
        layout.addWidget(progress)

        progress_label = QLabel(f"{self.course.progress_percent:.0f}% completado")
        progress_label.setObjectName("CardSubtitle")
        layout.addWidget(progress_label)

    def _make_badge(self, text: str, kind: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(f"Badge{kind}")
        return label

    def _make_level_badge(self) -> QLabel:
        level_value = self.course.level.value if hasattr(self.course.level, "value") else str(self.course.level)
        level_map = {"beginner": ("Principiante", "Success"), "intermediate": ("Intermedio", "Warning"), "advanced": ("Avanzado", "Danger")}
        text, kind = level_map.get(level_value, (level_value, "Info"))
        return self._make_badge(text, kind)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (nombre requerido por Qt)
        super().mousePressEvent(event)
        self.clicked.emit(self.course)
