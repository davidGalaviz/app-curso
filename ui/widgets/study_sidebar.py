from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

from services.course_service import TreeNode

ROLE_NODE_TYPE = Qt.UserRole
ROLE_ITEM_ID = Qt.UserRole + 1


class StudySidebarTree(QTreeWidget):
    """
    Panel de navegación del curso en Modo Estudiante: una lista simple
    y limpia -- encabezados de sección en mayúsculas/negrita con
    flecha de expandir/colapsar, y lecciones/quizzes como filas de
    texto plano debajo, sin iconos. El ítem seleccionado se resalta
    con un color sólido de ancho completo.

    A diferencia de `CourseTreeExplorer` (usado en el Modo Creador),
    este árbol es de solo lectura: no admite arrastrar para reordenar
    ni menú contextual, y las secciones no son seleccionables (solo
    se pueden expandir/colapsar).
    """

    lesson_selected = Signal(str)
    quiz_selected = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("StudySidebarTree")
        self.setHeaderHidden(True)
        self.setSelectionMode(QTreeWidget.SingleSelection)
        self.setDragDropMode(QTreeWidget.NoDragDrop)
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.setIndentation(14)
        self.setAnimated(True)
        self.itemClicked.connect(self._on_item_clicked)

    def load_course(self, _course_id: str, roots: list[TreeNode]) -> None:
        self.clear()
        for root in roots:
            self._add_section_node(None, root)
        self.expandAll()

    def _add_section_node(self, parent_item, node: TreeNode) -> None:
        section_item = QTreeWidgetItem(parent_item) if parent_item is not None else QTreeWidgetItem()
        section_item.setText(0, node.section.title.upper())
        font = section_item.font(0)
        font.setBold(True)
        font.setPointSize(max(font.pointSize() - 1, 8))
        section_item.setFont(0, font)
        section_item.setData(0, ROLE_NODE_TYPE, "section")
        # No seleccionable: un clic solo expande/colapsa, como en la referencia visual.
        section_item.setFlags(section_item.flags() & ~Qt.ItemIsSelectable)

        if parent_item is None:
            self.addTopLevelItem(section_item)

        for lesson in node.lessons:
            item = QTreeWidgetItem(section_item)
            item.setText(0, lesson.title)
            item.setData(0, ROLE_NODE_TYPE, "lesson")
            item.setData(0, ROLE_ITEM_ID, lesson.id)

        for quiz in node.quizzes:
            item = QTreeWidgetItem(section_item)
            item.setText(0, quiz.title)
            item.setData(0, ROLE_NODE_TYPE, "quiz")
            item.setData(0, ROLE_ITEM_ID, quiz.id)

        for child in node.children:
            self._add_section_node(section_item, child)

    def _on_item_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        node_type = item.data(0, ROLE_NODE_TYPE)
        item_id = item.data(0, ROLE_ITEM_ID)
        if node_type == "lesson":
            self.lesson_selected.emit(item_id)
        elif node_type == "quiz":
            self.quiz_selected.emit(item_id)
        elif node_type == "section":
            item.setExpanded(not item.isExpanded())
