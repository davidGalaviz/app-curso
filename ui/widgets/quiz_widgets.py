from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from models.quiz import Question, QuestionType


class QuestionAnswerWidget(QFrame):
    """
    Widget que renderiza una pregunta según su tipo y expone
    `get_answer()` con el valor actual capturado del usuario.
    """

    def __init__(self, question: Question, index: int, parent=None) -> None:
        super().__init__(parent)
        self.question = question
        self.setObjectName("Card")
        self._get_answer: Callable[[], object] = lambda: None
        self._build_ui(index)

    def _build_ui(self, index: int) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        prompt = QLabel(f"{index}. {self.question.prompt}")
        prompt.setObjectName("CardTitle")
        prompt.setWordWrap(True)
        layout.addWidget(prompt)

        builder = _ANSWER_BUILDERS.get(self.question.type)
        if builder:
            body, getter = builder(self.question)
            layout.addWidget(body)
            self._get_answer = getter

    def get_answer(self) -> object:
        return self._get_answer()


def _build_single_or_bool(question: Question) -> tuple[QWidget, Callable[[], object]]:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    group = QButtonGroup(container)
    buttons: list[QRadioButton] = []
    for option in question.options:
        button = QRadioButton(str(option))
        group.addButton(button)
        buttons.append(button)
        layout.addWidget(button)

    def getter() -> object:
        for button in buttons:
            if button.isChecked():
                return [button.text()]
        return []

    return container, getter


def _build_multiple(question: Question) -> tuple[QWidget, Callable[[], object]]:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    checkboxes: list[QCheckBox] = []
    for option in question.options:
        checkbox = QCheckBox(str(option))
        checkboxes.append(checkbox)
        layout.addWidget(checkbox)

    def getter() -> object:
        return [c.text() for c in checkboxes if c.isChecked()]

    return container, getter


def _build_ordering(question: Question) -> tuple[QWidget, Callable[[], object]]:
    hint = QListWidget()
    hint.setDragDropMode(QListWidget.InternalMove)
    hint.setMaximumHeight(140)
    for option in question.options:
        QListWidgetItem(str(option), hint)

    def getter() -> object:
        return [hint.item(i).text() for i in range(hint.count())]

    return hint, getter


def _build_matching(question: Question) -> tuple[QWidget, Callable[[], object]]:
    """
    Interfaz simplificada de relacionar columnas: por cada elemento de
    la izquierda se ofrece un campo de texto donde el usuario escribe
    el elemento derecho que considera correspondiente.
    """
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    inputs: list[tuple[str, QLineEdit]] = []

    for pair in question.options:
        left = pair.get("left", "") if isinstance(pair, dict) else str(pair)
        row = QWidget()
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(f"{left}  →")
        edit = QLineEdit()
        edit.setPlaceholderText("Escribe la coincidencia…")
        row_layout.addWidget(label)
        row_layout.addWidget(edit)
        layout.addWidget(row)
        inputs.append((left, edit))

    def getter() -> object:
        return [{"left": left, "right": edit.text()} for left, edit in inputs]

    return container, getter


def _build_short_answer(question: Question) -> tuple[QWidget, Callable[[], object]]:
    edit = QLineEdit()
    edit.setPlaceholderText("Tu respuesta…")

    def getter() -> object:
        return edit.text()

    return edit, getter


_ANSWER_BUILDERS: dict[QuestionType, Callable[[Question], tuple[QWidget, Callable[[], object]]]] = {
    QuestionType.SINGLE_CHOICE: _build_single_or_bool,
    QuestionType.TRUE_FALSE: _build_single_or_bool,
    QuestionType.MULTIPLE_CHOICE: _build_multiple,
    QuestionType.ORDERING: _build_ordering,
    QuestionType.MATCHING: _build_matching,
    QuestionType.SHORT_ANSWER: _build_short_answer,
}
