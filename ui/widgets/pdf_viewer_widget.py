from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class PdfViewerWidget(QWidget):
    """
    Visor de PDF integrado que abre el documento directamente desde su
    ruta absoluta original (nunca se copia el archivo al proyecto).
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        toolbar = QHBoxLayout()
        self.page_label = QLabel("Página 1")
        self.page_label.setObjectName("CardSubtitle")

        prev_button = QPushButton("‹")
        prev_button.setObjectName("IconButton")
        next_button = QPushButton("›")
        next_button.setObjectName("IconButton")
        zoom_in_button = QPushButton("+")
        zoom_in_button.setObjectName("IconButton")
        zoom_out_button = QPushButton("–")
        zoom_out_button.setObjectName("IconButton")

        prev_button.clicked.connect(self._go_previous_page)
        next_button.clicked.connect(self._go_next_page)
        zoom_in_button.clicked.connect(lambda: self._zoom(1.15))
        zoom_out_button.clicked.connect(lambda: self._zoom(1 / 1.15))

        toolbar.addWidget(prev_button)
        toolbar.addWidget(self.page_label)
        toolbar.addWidget(next_button)
        toolbar.addStretch()
        toolbar.addWidget(zoom_out_button)
        toolbar.addWidget(zoom_in_button)
        layout.addLayout(toolbar)

        self.document = QPdfDocument(self)
        self.view = QPdfView(self)
        self.view.setDocument(self.document)
        self.view.setPageMode(QPdfView.PageMode.SinglePage)
        self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        layout.addWidget(self.view, 1)

        self._current_page = 0

    def load(self, path: str) -> None:
        self.document.load(path)
        self._current_page = 0
        self._refresh_page_label()

    def _go_previous_page(self) -> None:
        if self._current_page > 0:
            self._current_page -= 1
            self._jump_to_current_page()

    def _go_next_page(self) -> None:
        if self._current_page < self.document.pageCount() - 1:
            self._current_page += 1
            self._jump_to_current_page()

    def _jump_to_current_page(self) -> None:
        navigator = self.view.pageNavigator()
        if navigator is not None:
            navigator.jump(self._current_page, QPointF(0, 0))
        self._refresh_page_label()

    def _zoom(self, factor: float) -> None:
        self.view.setZoomFactor(self.view.zoomFactor() * factor)

    def _refresh_page_label(self) -> None:
        total = max(self.document.pageCount(), 1)
        self.page_label.setText(f"Página {self._current_page + 1} de {total}")
