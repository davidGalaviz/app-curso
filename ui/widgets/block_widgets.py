from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from models.lesson import BlockType, ContentBlock
from services.media_service import MediaService

BLOCK_ICONS = {
    BlockType.TEXT: "📝",
    BlockType.VIDEO: "🎬",
    BlockType.PDF: "📕",
    BlockType.IMAGE: "🖼️",
    BlockType.FILE: "📎",
    BlockType.CODE: "💻",
    BlockType.LINK: "🔗",
    BlockType.NOTE: "🗒️",
    BlockType.LIST: "📋",
}

BLOCK_LABELS = {
    BlockType.TEXT: "Texto enriquecido",
    BlockType.VIDEO: "Video",
    BlockType.PDF: "PDF",
    BlockType.IMAGE: "Imagen",
    BlockType.FILE: "Archivo adjunto",
    BlockType.CODE: "Código",
    BlockType.LINK: "Enlace",
    BlockType.NOTE: "Nota",
    BlockType.LIST: "Lista",
}


class BlockWidget(QFrame):
    """
    Contenedor visual de un bloque individual del editor de lecciones.

    Cada bloque expone una cabecera común (tipo + acciones) y un
    cuerpo específico según su `BlockType`. El contenido del bloque
    (`self.block.data`) se mantiene sincronizado en cada edición para
    que el guardado de la lección sea inmediato.
    """

    changed = Signal()
    move_up_requested = Signal(str)
    move_down_requested = Signal(str)
    duplicate_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, block: ContentBlock, parent=None) -> None:
        super().__init__(parent)
        self.block = block
        self.setObjectName("BlockContainer")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 14)
        layout.setSpacing(8)

        header = QHBoxLayout()
        icon = BLOCK_ICONS.get(self.block.type, "📦")
        label = QLabel(f"{icon}  {BLOCK_LABELS.get(self.block.type, self.block.type)}")
        label.setObjectName("BlockTypeLabel")
        header.addWidget(label)
        header.addStretch()

        for text, handler in (
            ("↑", lambda: self.move_up_requested.emit(self.block.block_id)),
            ("↓", lambda: self.move_down_requested.emit(self.block.block_id)),
            ("⧉", lambda: self.duplicate_requested.emit(self.block.block_id)),
            ("✕", lambda: self.delete_requested.emit(self.block.block_id)),
        ):
            button = QPushButton(text)
            button.setObjectName("IconButton")
            button.setFixedSize(26, 26)
            button.clicked.connect(handler)
            header.addWidget(button)

        layout.addLayout(header)

        body = self._build_body()
        if body is not None:
            layout.addWidget(body)

    def _emit_changed(self) -> None:
        self.changed.emit()

    def _build_body(self) -> Optional[QWidget]:
        builder = _BODY_BUILDERS.get(self.block.type)
        if builder is None:
            return None
        return builder(self)


def _build_text_body(widget: BlockWidget) -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)

    editor = QTextEdit()
    editor.setAcceptRichText(True)
    editor.setPlaceholderText("Escribe el contenido de este bloque…")
    editor.setHtml(widget.block.data.get("html", ""))

    height_row = QHBoxLayout()
    height_row.addWidget(QLabel("Alto del bloque:"))
    height_spin = QSpinBox()
    height_spin.setRange(80, 1200)
    height_spin.setSingleStep(20)
    height_spin.setSuffix(" px")
    height_spin.setValue(int(widget.block.data.get("height", 200)))
    height_row.addWidget(height_spin)
    height_row.addStretch()
    layout.addLayout(height_row)

    editor.setFixedHeight(height_spin.value())
    layout.addWidget(editor)

    def on_text_change() -> None:
        widget.block.data["html"] = editor.toHtml()
        widget._emit_changed()

    def on_height_change(value: int) -> None:
        editor.setFixedHeight(value)
        widget.block.data["height"] = value
        widget._emit_changed()

    editor.textChanged.connect(on_text_change)
    height_spin.valueChanged.connect(on_height_change)
    widget.block.data.setdefault("height", height_spin.value())
    return container


def _build_media_body(kind: str) -> Callable[[BlockWidget], QWidget]:
    """Constructor genérico para bloques que referencian un archivo externo (video/pdf/imagen/adjunto)."""

    def builder(widget: BlockWidget) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        path_label = QLineEdit(widget.block.data.get("path", ""))
        path_label.setPlaceholderText("Ninguna ruta seleccionada")
        path_label.setReadOnly(True)
        layout.addWidget(path_label, 1)

        pick_button = QPushButton("Seleccionar archivo…")

        def choose_file() -> None:
            file_path, _ = QFileDialog.getOpenFileName(widget, "Seleccionar archivo")
            if file_path:
                reference = MediaService.build_reference(file_path)
                widget.block.data.update(reference)
                path_label.setText(reference["path"])
                widget._emit_changed()

        pick_button.clicked.connect(choose_file)
        layout.addWidget(pick_button)
        return container

    return builder


def _build_code_body(widget: BlockWidget) -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)

    lang_row = QHBoxLayout()
    lang_row.addWidget(QLabel("Lenguaje:"))
    lang_combo = QComboBox()
    lang_combo.addItems(
        ["python", "javascript", "typescript", "java", "c", "cpp", "csharp", "html", "css", "sql", "bash", "otro"]
    )
    current_lang = widget.block.data.get("language", "python")
    if current_lang in [lang_combo.itemText(i) for i in range(lang_combo.count())]:
        lang_combo.setCurrentText(current_lang)
    lang_row.addWidget(lang_combo)
    lang_row.addStretch()
    layout.addLayout(lang_row)

    code_editor = QPlainTextEdit()
    code_editor.setPlainText(widget.block.data.get("code", ""))
    code_editor.setPlaceholderText("// Escribe tu código aquí")
    code_editor.setMinimumHeight(120)
    code_editor.setStyleSheet("font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 12px;")
    layout.addWidget(code_editor)

    def on_change() -> None:
        widget.block.data["code"] = code_editor.toPlainText()
        widget.block.data["language"] = lang_combo.currentText()
        widget._emit_changed()

    code_editor.textChanged.connect(on_change)
    lang_combo.currentTextChanged.connect(on_change)
    return container


def _build_link_body(widget: BlockWidget) -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)

    url_edit = QLineEdit(widget.block.data.get("url", ""))
    url_edit.setPlaceholderText("https://…")
    label_edit = QLineEdit(widget.block.data.get("label", ""))
    label_edit.setPlaceholderText("Texto a mostrar (opcional)")

    def on_change() -> None:
        widget.block.data["url"] = url_edit.text()
        widget.block.data["label"] = label_edit.text()
        widget._emit_changed()

    url_edit.textChanged.connect(on_change)
    label_edit.textChanged.connect(on_change)

    layout.addWidget(url_edit)
    layout.addWidget(label_edit)
    return container


def _build_note_body(widget: BlockWidget) -> QWidget:
    editor = QPlainTextEdit(widget.block.data.get("text", ""))
    editor.setPlaceholderText("Nota rápida…")
    editor.setMinimumHeight(60)
    editor.setStyleSheet("background-color: rgba(245, 181, 68, 0.08); border: 1px solid #f5b544;")

    def on_change() -> None:
        widget.block.data["text"] = editor.toPlainText()
        widget._emit_changed()

    editor.textChanged.connect(on_change)
    return editor


def _build_list_body(widget: BlockWidget) -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)

    ordered_check = QCheckBox("Lista numerada")
    ordered_check.setChecked(widget.block.data.get("ordered", False))
    layout.addWidget(ordered_check)

    items_editor = QPlainTextEdit("\n".join(widget.block.data.get("items", [])))
    items_editor.setPlaceholderText("Un elemento por línea…")
    items_editor.setMinimumHeight(80)
    layout.addWidget(items_editor)

    def on_change() -> None:
        widget.block.data["ordered"] = ordered_check.isChecked()
        widget.block.data["items"] = [
            line for line in items_editor.toPlainText().split("\n") if line.strip()
        ]
        widget._emit_changed()

    ordered_check.toggled.connect(on_change)
    items_editor.textChanged.connect(on_change)
    return container


_BODY_BUILDERS: dict[BlockType, Callable[[BlockWidget], QWidget]] = {
    BlockType.TEXT: _build_text_body,
    BlockType.VIDEO: _build_media_body("video"),
    BlockType.PDF: _build_media_body("pdf"),
    BlockType.IMAGE: _build_media_body("image"),
    BlockType.FILE: _build_media_body("file"),
    BlockType.CODE: _build_code_body,
    BlockType.LINK: _build_link_body,
    BlockType.NOTE: _build_note_body,
    BlockType.LIST: _build_list_body,
}


class BlockListWidget(QListWidget):
    """
    Lista de bloques con soporte de reordenamiento por drag & drop.

    Cada QListWidgetItem aloja un BlockWidget a través de
    `setItemWidget`, así el drag & drop nativo de Qt reordena tanto la
    fila lógica como el contenido visual del bloque.
    """

    blocks_reordered = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setDragDropMode(QListWidget.InternalMove)
        self.setSpacing(10)
        self.setStyleSheet("QListWidget { border: none; background: transparent; }")
        self.model().rowsMoved.connect(lambda *_: self.blocks_reordered.emit())

    def add_block_widget(self, block_widget: BlockWidget) -> QListWidgetItem:
        item = QListWidgetItem(self)
        block_widget.adjustSize()
        item.setSizeHint(block_widget.sizeHint().expandedTo(block_widget.minimumSizeHint()))
        item.setData(Qt.UserRole, block_widget.block.block_id)
        self.addItem(item)
        self.setItemWidget(item, block_widget)
        return item

    def ordered_block_ids(self) -> list[str]:
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]
