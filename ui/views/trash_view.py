from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.trash_service import NODE_LABELS, TrashService
from ui.widgets.toast import notify
from utils.helpers import apply_shadow

NODE_ICONS = {"section": "📁", "lesson": "📄", "quiz": "❓"}


class TrashView(QWidget):
    """
    Papelera: secciones, lecciones y quizzes eliminados desde el Modo
    Creador, con opción de restaurarlos o borrarlos definitivamente.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.trash_service = TrashService()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("🗑️  Papelera")
        title.setObjectName("TopBarTitle")
        header.addWidget(title)
        header.addStretch()

        self.empty_button = QPushButton("Vaciar papelera")
        self.empty_button.setObjectName("DangerButton")
        self.empty_button.clicked.connect(self._empty_trash)
        header.addWidget(self.empty_button)
        layout.addLayout(header)

        hint = QLabel("Los elementos eliminados desde el Modo Creador aparecen aquí antes de borrarse para siempre.")
        hint.setObjectName("CardSubtitle")
        layout.addWidget(hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll, 1)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setSpacing(10)
        scroll.setWidget(self.list_container)

        self.refresh()

    def refresh(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        entries = self.trash_service.list_trash()
        self.empty_button.setEnabled(bool(entries))

        if not entries:
            empty_label = QLabel("La papelera está vacía.")
            empty_label.setObjectName("CardSubtitle")
            self.list_layout.addWidget(empty_label)
            self.list_layout.addStretch()
            return

        for entry in entries:
            self.list_layout.addWidget(self._build_row(entry))
        self.list_layout.addStretch()

    def _build_row(self, entry) -> QFrame:
        row = QFrame()
        row.setObjectName("Card")
        apply_shadow(row, blur_radius=10, y_offset=2)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(16, 12, 16, 12)

        icon = QLabel(NODE_ICONS.get(entry.node_type, "📦"))
        icon.setStyleSheet("font-size: 18px;")
        layout.addWidget(icon)

        text_layout = QVBoxLayout()
        title_label = QLabel(entry.title)
        title_label.setObjectName("CardTitle")
        subtitle = QLabel(f"{NODE_LABELS.get(entry.node_type, entry.node_type)} · {entry.course_title}")
        subtitle.setObjectName("CardSubtitle")
        text_layout.addWidget(title_label)
        text_layout.addWidget(subtitle)
        layout.addLayout(text_layout, 1)

        restore_button = QPushButton("↩ Restaurar")
        restore_button.clicked.connect(lambda: self._restore(entry))
        layout.addWidget(restore_button)

        delete_button = QPushButton("Eliminar para siempre")
        delete_button.setObjectName("DangerButton")
        delete_button.clicked.connect(lambda: self._purge(entry))
        layout.addWidget(delete_button)

        return row

    def _restore(self, entry) -> None:
        self.trash_service.restore(entry.node_type, entry.item_id)
        notify(f"«{entry.title}» restaurado", "success")
        self.refresh()

    def _purge(self, entry) -> None:
        confirm = QMessageBox.question(
            self, "Eliminar para siempre",
            f"«{entry.title}» se borrará definitivamente y no podrá recuperarse. ¿Continuar?",
        )
        if confirm != QMessageBox.Yes:
            return
        self.trash_service.purge(entry.node_type, entry.item_id)
        notify("Eliminado definitivamente", "info")
        self.refresh()

    def _empty_trash(self) -> None:
        confirm = QMessageBox.question(
            self, "Vaciar papelera",
            "Se eliminarán definitivamente todos los elementos de la papelera. ¿Continuar?",
        )
        if confirm != QMessageBox.Yes:
            return
        count = self.trash_service.empty_trash()
        notify(f"Papelera vaciada ({count} elementos)", "info")
        self.refresh()
