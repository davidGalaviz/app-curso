from __future__ import annotations

import shutil
import time
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from models.lesson import BlockType, Lesson
from models.progress import ItemType
from services.media_service import MediaService
from services.progress_service import ProgressService
from ui.widgets.pdf_viewer_widget import PdfViewerWidget
from ui.widgets.toast import notify
from ui.widgets.video_player_widget import VideoPlayerWidget
from utils.helpers import apply_shadow


class LessonPlayerWidget(QWidget):
    """
    Renderiza una lección en modo lectura/consumo, bloque por bloque.

    Tiene dos variantes visuales controladas por `article_style`:
      - False (por defecto, "Modo Bloques"): cada bloque va dentro de
        una tarjeta con sombra y el botón de completada es grande y
        prominente en el encabezado.
      - True ("Modo Artículo"): los bloques fluyen sin tarjetas ni
        sombras, como el cuerpo de un documento, y el botón de
        completada es un ícono pequeño y discreto.
    """

    def __init__(self, progress_service: ProgressService, article_style: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = progress_service
        self.article_style = article_style
        self.lesson: Optional[Lesson] = None
        self._session_start = 0.0
        self._is_completed = False
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setObjectName("TopBarTitle")
        header.addWidget(self.title_label)
        header.addStretch()

        if self.article_style:
            self.complete_button = QPushButton("✓")
            self.complete_button.setObjectName("IconButton")
            self.complete_button.setFixedSize(34, 34)
            self.complete_button.setToolTip("Marcar/desmarcar como completada")
        else:
            self.complete_button = QPushButton("Marcar como completada ✓")
            self.complete_button.setObjectName("PrimaryButton")
        self.complete_button.clicked.connect(self._toggle_completed)
        header.addWidget(self.complete_button)

        header_widget = QWidget()
        header_widget.setLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        content_margin = 4 if self.article_style else 4
        self.content_layout.setContentsMargins(content_margin, 4, content_margin, 32)
        self.content_layout.setSpacing(22 if self.article_style else 16)
        scroll.setWidget(self.content_widget)

        wrapper = QVBoxLayout()
        if self.article_style:
            wrapper.setContentsMargins(48, 28, 48, 24)
        else:
            wrapper.setContentsMargins(24, 20, 24, 20)
        wrapper.setSpacing(14)
        wrapper.addWidget(header_widget)
        wrapper.addWidget(scroll, 1)
        outer.addLayout(wrapper)

    def load_lesson(self, course_id: str, lesson: Lesson) -> None:
        self._flush_time_spent()
        self.course_id = course_id
        self.lesson = lesson
        self._session_start = time.monotonic()
        self.title_label.setText(lesson.title)
        self._refresh_complete_button()

        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if lesson.description:
            description = QLabel(lesson.description)
            description.setObjectName("CardSubtitle")
            description.setWordWrap(True)
            self.content_layout.addWidget(description)

        for block in sorted(lesson.blocks, key=lambda b: b.order):
            self.content_layout.addWidget(self._render_block(block))
        self.content_layout.addStretch()

    def _render_block(self, block) -> QWidget:
        if self.article_style:
            container = QWidget()
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
        else:
            container = QFrame()
            container.setObjectName("Card")
            apply_shadow(container, blur_radius=10, y_offset=2)
            layout = QVBoxLayout(container)
            layout.setContentsMargins(16, 14, 16, 14)

        if block.type == BlockType.TEXT:
            viewer = QTextBrowser()
            viewer.setHtml(block.data.get("html", ""))
            viewer.setFixedHeight(int(block.data.get("height", 200)))
            if self.article_style:
                viewer.setStyleSheet("border: none; background: transparent; font-size: 14px;")
            layout.addWidget(viewer)

        elif block.type == BlockType.VIDEO:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                player = VideoPlayerWidget()
                start_position = 0.0
                progress = self.progress_service.progress_repo.get_for_item(self.course_id, self.lesson.id)
                if progress:
                    start_position = progress.video_position_seconds
                player.position_changed_seconds.connect(
                    lambda seconds: self.progress_service.save_video_position(self.course_id, self.lesson.id, seconds)
                )
                layout.addWidget(player)
                player.load(path, start_position)

        elif block.type == BlockType.PDF:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                filename = block.data.get("filename") or MediaService.get_filename(path)

                header = QHBoxLayout()
                icon_label = QLabel("📄")
                icon_label.setStyleSheet("font-size: 20px;")
                header.addWidget(icon_label)

                title_label = QLabel(filename)
                title_label.setObjectName("CardTitle")
                header.addWidget(title_label, 1)

                download_button = QPushButton("⬇  Descargar")
                download_button.clicked.connect(lambda _checked=False, p=path, n=filename: self._download_file(p, n))
                header.addWidget(download_button)
                layout.addLayout(header)

                pdf_viewer = PdfViewerWidget()
                pdf_viewer.setMinimumHeight(500)
                pdf_viewer.load(path)
                layout.addWidget(pdf_viewer)

        elif block.type == BlockType.IMAGE:
            path = block.data.get("path", "")
            if not MediaService.file_exists(path):
                layout.addWidget(self._missing_file_label(path))
            else:
                image_label = QLabel()
                pixmap = QPixmap(path)
                image_label.setPixmap(pixmap.scaledToWidth(760, Qt.SmoothTransformation))
                layout.addWidget(image_label)

        elif block.type == BlockType.FILE:
            path = block.data.get("path", "")
            filename = block.data.get("filename", path)
            row = QHBoxLayout()
            row.addWidget(QLabel(f"📎 {filename}"))
            open_button = QPushButton("Abrir archivo")
            open_button.clicked.connect(lambda: self._open_attachment(path))
            row.addWidget(open_button)
            row.addStretch()
            layout.addLayout(row)

        elif block.type == BlockType.CODE:
            code_view = QTextBrowser()
            code_view.setPlainText(block.data.get("code", ""))
            code_view.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace;")
            code_view.setFixedHeight(180)
            layout.addWidget(code_view)

        elif block.type == BlockType.LINK:
            url = block.data.get("url", "")
            label = block.data.get("label") or url
            link_label = QLabel(f'🔗 <a href="{url}" style="color:#7c6cf6;">{label}</a>')
            link_label.setOpenExternalLinks(True)
            layout.addWidget(link_label)

        elif block.type == BlockType.NOTE:
            note_label = QLabel(block.data.get("text", ""))
            note_label.setWordWrap(True)
            note_label.setStyleSheet(
                "background-color: rgba(245,181,68,0.1); border-left: 3px solid #f5b544; padding: 10px;"
            )
            layout.addWidget(note_label)

        elif block.type == BlockType.LIST:
            items = block.data.get("items", [])
            ordered = block.data.get("ordered", False)
            html_items = "".join(f"<li>{item}</li>" for item in items)
            tag = "ol" if ordered else "ul"
            list_label = QLabel(f"<{tag}>{html_items}</{tag}>")
            list_label.setWordWrap(True)
            layout.addWidget(list_label)

        return container

    def _missing_file_label(self, path: str) -> QLabel:
        label = QLabel(f"⚠️ Archivo no encontrado en la ruta original:\n{path}")
        label.setObjectName("BadgeDanger")
        label.setWordWrap(True)
        return label

    def _open_attachment(self, path: str) -> None:
        try:
            MediaService.open_with_default_app(path)
        except FileNotFoundError as exc:
            QMessageBox.warning(self, "Archivo no encontrado", str(exc))

    def _download_file(self, path: str, filename: str) -> None:
        if not MediaService.file_exists(path):
            notify("El archivo original ya no existe en esa ruta", "error")
            return
        destination, _ = QFileDialog.getSaveFileName(self, "Guardar como…", filename)
        if not destination:
            return
        try:
            shutil.copy2(path, destination)
            notify(f"«{filename}» descargado", "success")
        except OSError as exc:
            notify(f"No se pudo descargar el archivo: {exc}", "error")

    def _toggle_completed(self) -> None:
        if not self.lesson:
            return
        new_state = not self._is_completed
        self.progress_service.mark_lesson_completed(self.course_id, self.lesson.id, new_state)
        self._is_completed = new_state
        self._apply_complete_button_style()
        notify(
            "Lección marcada como completada" if new_state else "Se quitó la marca de completada",
            "success" if new_state else "info",
        )

    def _refresh_complete_button(self) -> None:
        if not self.lesson:
            return
        record = self.progress_service.progress_repo.get_for_item(self.course_id, self.lesson.id)
        self._is_completed = bool(record and record.completed)
        self._apply_complete_button_style()

    def _apply_complete_button_style(self) -> None:
        if self.article_style:
            self.complete_button.setText("✓" if not self._is_completed else "✓ ✔")
            self.complete_button.setToolTip(
                "Marcar como completada" if not self._is_completed else "Completada · clic para desmarcar"
            )
            self.complete_button.setObjectName("PrimaryButton" if self._is_completed else "IconButton")
        else:
            if self._is_completed:
                self.complete_button.setText("✓ Completada (clic para desmarcar)")
                self.complete_button.setObjectName("")
            else:
                self.complete_button.setText("Marcar como completada ✓")
                self.complete_button.setObjectName("PrimaryButton")
        # Reaplica la hoja de estilos al botón tras cambiar su objectName.
        self.complete_button.style().unpolish(self.complete_button)
        self.complete_button.style().polish(self.complete_button)

    def _flush_time_spent(self) -> None:
        if self.lesson and self._session_start:
            elapsed = time.monotonic() - self._session_start
            if elapsed > 1:
                self.progress_service.add_time_spent(self.course_id, self.lesson.id, ItemType.LESSON, elapsed)
