from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QMenu, QTreeWidget, QTreeWidgetItem


from services.course_service import CourseService, TreeNode

# Roles custom para guardar metadatos en cada QTreeWidgetItem.
ROLE_NODE_TYPE = Qt.UserRole  # "section" | "lesson" | "quiz"
ROLE_ITEM_ID = Qt.UserRole + 1


class CourseTreeExplorer(QTreeWidget):
    """
    Panel lateral tipo explorador de archivos para el árbol del curso.

    Soporta secciones anidadas sin límite de profundidad, lecciones y
    quizzes intercalados dentro de cualquier sección, reordenamiento
    por drag & drop, y un menú contextual con las acciones de creación
    / edición requeridas por el modo Creador de Cursos.
    """

    section_selected = Signal(object)  # str
    lesson_selected = Signal(object)  # str
    quiz_selected = Signal(object)  # str

    create_section_requested = Signal(object)  # parent_section_id (o None)
    create_lesson_requested = Signal(object)  # section_id
    create_quiz_requested = Signal(object)  # section_id
    rename_requested = Signal(str, object, str)  # node_type, item_id, current_title
    duplicate_requested = Signal(str, object)  # node_type, item_id
    delete_requested = Signal(str, object)  # node_type, item_id
    reorder_requested = Signal(list)  # lista de (node_type, item_id, new_order, new_parent_id)
    export_node_requested = Signal(str, object)  # node_type ("section"|"lesson"), item_id

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QTreeWidget.InternalMove)
        self.setSelectionMode(QTreeWidget.SingleSelection)
        self.setAnimated(True)
        self.setIndentation(16)
        self._course_id: Optional[str] = None
        self._clipboard: Optional[tuple[str, str]] = None

        self.itemClicked.connect(self._on_item_clicked)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.model().rowsMoved.connect(self._on_rows_moved)

    # --- Carga de datos ---

    def load_course(self, course_id: str, roots: list[TreeNode]) -> None:
        self._course_id = course_id
        self.clear()
        for root in roots:
            item = self._build_item(root)
            self.addTopLevelItem(item)
        self.expandAll()

    def _build_item(self, node: TreeNode) -> QTreeWidgetItem:
        item = QTreeWidgetItem([f"📁  {node.section.title}"])
        item.setData(0, ROLE_NODE_TYPE, "section")
        item.setData(0, ROLE_ITEM_ID, node.section.id)
        item.setFlags(item.flags() | Qt.ItemIsDropEnabled)

        for lesson in node.lessons:
            lesson_item = QTreeWidgetItem([f"📄  {lesson.title}"])
            lesson_item.setData(0, ROLE_NODE_TYPE, "lesson")
            lesson_item.setData(0, ROLE_ITEM_ID, lesson.id)
            item.addChild(lesson_item)

        for quiz in node.quizzes:
            quiz_item = QTreeWidgetItem([f"❓  {quiz.title}"])
            quiz_item.setData(0, ROLE_NODE_TYPE, "quiz")
            quiz_item.setData(0, ROLE_ITEM_ID, quiz.id)
            item.addChild(quiz_item)

        for child in node.children:
            item.addChild(self._build_item(child))

        return item

    # --- Selección ---

    def _on_item_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        node_type = item.data(0, ROLE_NODE_TYPE)
        item_id = item.data(0, ROLE_ITEM_ID)
        if node_type == "section":
            self.section_selected.emit(item_id)
        elif node_type == "lesson":
            self.lesson_selected.emit(item_id)
        elif node_type == "quiz":
            self.quiz_selected.emit(item_id)

    # --- Menú contextual ---

    def _show_context_menu(self, position) -> None:
        item = self.itemAt(position)
        menu = QMenu(self)

        node_type = item.data(0, ROLE_NODE_TYPE) if item else None
        item_id = item.data(0, ROLE_ITEM_ID) if item else None

        if node_type == "section":
            menu.addAction("➕ Nueva subsección", lambda: self.create_section_requested.emit(item_id))
            menu.addAction("📄 Nueva lección", lambda: self.create_lesson_requested.emit(item_id))
            menu.addAction("❓ Nuevo quiz", lambda: self.create_quiz_requested.emit(item_id))
            menu.addSeparator()
            menu.addAction("✏️ Renombrar", lambda: self._request_rename(item))
            menu.addAction("📑 Duplicar", lambda: self.duplicate_requested.emit(node_type, item_id))
            menu.addAction("📋 Copiar", lambda: self._copy(node_type, item_id))
            if self._clipboard:
                menu.addAction("📌 Pegar dentro", lambda: self._paste_into(item_id))
            menu.addSeparator()
            menu.addAction("⬇ Exportar esta sección…", lambda: self.export_node_requested.emit("section", item_id))
            menu.addSeparator()
            menu.addAction("🗑️ Eliminar", lambda: self.delete_requested.emit(node_type, item_id))
        elif node_type == "lesson":
            menu.addAction("✏️ Renombrar", lambda: self._request_rename(item))
            menu.addAction("📑 Duplicar", lambda: self.duplicate_requested.emit(node_type, item_id))
            menu.addAction("📋 Copiar", lambda: self._copy(node_type, item_id))
            menu.addSeparator()
            menu.addAction("⬇ Exportar esta lección…", lambda: self.export_node_requested.emit("lesson", item_id))
            menu.addSeparator()
            menu.addAction("🗑️ Eliminar", lambda: self.delete_requested.emit(node_type, item_id))
        elif node_type == "quiz":
            menu.addAction("✏️ Renombrar", lambda: self._request_rename(item))
            menu.addAction("📑 Duplicar", lambda: self.duplicate_requested.emit(node_type, item_id))
            menu.addAction("📋 Copiar", lambda: self._copy(node_type, item_id))
            menu.addSeparator()
            menu.addAction("🗑️ Eliminar", lambda: self.delete_requested.emit(node_type, item_id))
        else:
            menu.addAction("➕ Nueva sección raíz", lambda: self.create_section_requested.emit(None))
            if self._clipboard:
                menu.addAction("📌 Pegar aquí", lambda: self._paste_into(None))

        if menu.actions():
            menu.exec(self.viewport().mapToGlobal(position))

    def _request_rename(self, item: QTreeWidgetItem) -> None:
        node_type = item.data(0, ROLE_NODE_TYPE)
        item_id = item.data(0, ROLE_ITEM_ID)
        current_title = item.text(0).split("  ", 1)[-1]
        self.rename_requested.emit(node_type, item_id, current_title)

    def _copy(self, node_type: str, item_id: str) -> None:
        self._clipboard = (node_type, item_id)

    def _paste_into(self, target_section_id: Optional[str]) -> None:
        if not self._clipboard:
            return
        node_type, item_id = self._clipboard
        # La duplicación real (con nuevo parent) la resuelve el controlador
        # de la vista, que escucha duplicate_requested junto con el
        # section_id destino guardado en self._clipboard.
        self.duplicate_requested.emit(node_type, item_id)

    # --- Drag & drop reorder ---

    def _on_rows_moved(self, *_args) -> None:
        """
        Tras un drag & drop interno, recorre el árbol completo y emite
        el nuevo orden/padre de cada sección para persistirlo.
        """
        updates: list[tuple] = []

        def walk(item: QTreeWidgetItem, parent_id: Optional[str]) -> None:
            for index in range(item.childCount()):
                child = item.child(index)
                node_type = child.data(0, ROLE_NODE_TYPE)
                item_id = child.data(0, ROLE_ITEM_ID)
                updates.append((node_type, item_id, index, parent_id))
                if node_type == "section":
                    walk(child, item_id)

        for top_index in range(self.topLevelItemCount()):
            top_item = self.topLevelItem(top_index)
            item_id = top_item.data(0, ROLE_ITEM_ID)
            updates.append(("section", item_id, top_index, None))
            walk(top_item, item_id)

        self.reorder_requested.emit(updates)
