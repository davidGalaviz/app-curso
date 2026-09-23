from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from services.course_service import CourseService


def pick_course(parent: QWidget, prompt: str) -> Optional[str]:
    """Muestra un selector de curso existente y devuelve el id elegido (o None si se canceló)."""
    courses = CourseService().list_courses()
    if not courses:
        return None

    dialog = QDialog(parent)
    dialog.setWindowTitle("Elegir curso")
    layout = QVBoxLayout(dialog)

    label = QLabel(prompt)
    label.setWordWrap(True)
    layout.addWidget(label)

    combo = QComboBox()
    for course in courses:
        combo.addItem(course.title, course.id)
    layout.addWidget(combo)

    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    if dialog.exec() == QDialog.Accepted:
        return combo.currentData()
    return None
