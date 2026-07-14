from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from database.repositories.lesson_repository import LessonRepository
from models.lesson import BlockType, ContentBlock, Lesson
from ui.widgets.block_widgets import BLOCK_ICONS, BLOCK_LABELS, BlockListWidget, BlockWidget
from ui.widgets.toast import notify


class LessonEditorView(QWidget):
    """
    Editor visual de lecciones basado en bloques.

    Permite agregar bloques de cualquier tipo (texto, video, PDF,
    imagen, archivo, código, enlace, nota, lista), reordenarlos por
    drag & drop, duplicarlos y eliminarlos. El guardado se hace de
    forma explícita con el botón "Guardar lección", aunque cada
    cambio se refleja de inmediato en el modelo en memoria.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.lesson_repo = LessonRepository()
        self.lesson: Optional[Lesson] = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Título de la lección")
        header.addWidget(self.title_input, 1)

        save_button = QPushButton("Guardar lección")
        save_button.setObjectName("PrimaryButton")
        save_button.clicked.connect(self.save)
        header.addWidget(save_button)
        layout.addLayout(header)

        self.description_input = QPlainTextEdit()
        self.description_input.setPlaceholderText("Descripción opcional…")
        self.description_input.setFixedHeight(56)
        layout.addWidget(self.description_input)

        add_block_row = QHBoxLayout()
        add_block_button = QPushButton("＋ Agregar bloque")
        add_block_button.setObjectName("PrimaryButton")
        add_block_button.clicked.connect(self._show_add_block_menu)
        add_block_row.addWidget(add_block_button)
        add_block_row.addStretch()
        layout.addLayout(add_block_row)

        self.block_list = BlockListWidget()
        self.block_list.blocks_reordered.connect(self._sync_block_order)
        layout.addWidget(self.block_list, 1)

    # --- Carga / guardado ---

    def load_lesson(self, lesson: Lesson) -> None:
        self.lesson = lesson
        self.title_input.setText(lesson.title)
        self.description_input.setPlainText(lesson.description)
        self.block_list.clear()
        for block in sorted(lesson.blocks, key=lambda b: b.order):
            self._add_block_widget(block)

    def save(self) -> None:
        if not self.lesson:
            return
        self.lesson.title = self.title_input.text().strip() or "Lección sin título"
        self.lesson.description = self.description_input.toPlainText()
        self._sync_block_order()
        self.lesson_repo.replace(self.lesson)
        notify(f"Lección «{self.lesson.title}» guardada", "success")

    # --- Bloques ---

    def _show_add_block_menu(self) -> None:
        menu = QMenu(self)
        for block_type in BlockType:
            icon = BLOCK_ICONS.get(block_type, "📦")
            label = BLOCK_LABELS.get(block_type, block_type.value)
            menu.addAction(f"{icon}  {label}", lambda bt=block_type: self._add_new_block(bt))
        menu.exec(self.cursor().pos())

    def _add_new_block(self, block_type: BlockType) -> None:
        order = self.block_list.count()
        block = ContentBlock(type=block_type, order=order)
        self._add_block_widget(block)
        if self.lesson:
            self.lesson.blocks.append(block)

    def _add_block_widget(self, block: ContentBlock) -> None:
        widget = BlockWidget(block)
        widget.move_up_requested.connect(self._move_block_up)
        widget.move_down_requested.connect(self._move_block_down)
        widget.duplicate_requested.connect(self._duplicate_block)
        widget.delete_requested.connect(self._delete_block)
        self.block_list.add_block_widget(widget)

    def _find_row_by_block_id(self, block_id: str) -> int:
        for row in range(self.block_list.count()):
            item = self.block_list.item(row)
            if item.data(Qt.UserRole) == block_id:
                return row
        return -1

    def _move_block_up(self, block_id: str) -> None:
        row = self._find_row_by_block_id(block_id)
        if row > 0:
            self._swap_rows(row, row - 1)

    def _move_block_down(self, block_id: str) -> None:
        row = self._find_row_by_block_id(block_id)
        if 0 <= row < self.block_list.count() - 1:
            self._swap_rows(row, row + 1)

    def _swap_rows(self, row_a: int, row_b: int) -> None:
        target_row = max(row_a, row_b)
        widget = self.block_list.itemWidget(self.block_list.item(target_row))
        item = self.block_list.takeItem(target_row)
        self.block_list.insertItem(min(row_a, row_b), item)
        self.block_list.setItemWidget(item, widget)
        self._sync_block_order()

    def _duplicate_block(self, block_id: str) -> None:
        if not self.lesson:
            return
        original = next((b for b in self.lesson.blocks if b.block_id == block_id), None)
        if not original:
            return
        import copy
        import uuid

        duplicate = copy.deepcopy(original)
        duplicate.block_id = uuid.uuid4().hex
        duplicate.order = len(self.lesson.blocks)
        self.lesson.blocks.append(duplicate)
        self._add_block_widget(duplicate)

    def _delete_block(self, block_id: str) -> None:
        row = self._find_row_by_block_id(block_id)
        if row >= 0:
            self.block_list.takeItem(row)
        if self.lesson:
            self.lesson.blocks = [b for b in self.lesson.blocks if b.block_id != block_id]

    def _sync_block_order(self) -> None:
        if not self.lesson:
            return
        ordered_ids = self.block_list.ordered_block_ids()
        blocks_by_id = {b.block_id: b for b in self.lesson.blocks}
        for order, block_id in enumerate(ordered_ids):
            if block_id in blocks_by_id:
                blocks_by_id[block_id].order = order
