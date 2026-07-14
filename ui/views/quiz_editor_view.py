from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from database.repositories.quiz_repository import QuizRepository
from models.quiz import Question, QuestionType, Quiz
from ui.widgets.toast import notify

QUESTION_TYPE_LABELS = {
    QuestionType.SINGLE_CHOICE: "Opción múltiple (una respuesta)",
    QuestionType.MULTIPLE_CHOICE: "Varias respuestas",
    QuestionType.TRUE_FALSE: "Verdadero/Falso",
    QuestionType.MATCHING: "Relacionar columnas",
    QuestionType.ORDERING: "Ordenar pasos",
    QuestionType.SHORT_ANSWER: "Respuesta corta",
}


class QuestionEditorCard(QFrame):
    """Tarjeta de edición de una pregunta dentro del editor de quizzes."""

    def __init__(self, question: Question, on_delete, parent=None) -> None:
        super().__init__(parent)
        self.question = question
        self.setObjectName("Card")
        self._option_inputs: list[QLineEdit] = []
        self._correct_checks: list[QCheckBox] = []
        self._build_ui(on_delete)

    def _build_ui(self, on_delete) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        top_row = QHBoxLayout()
        self.type_combo = QComboBox()
        for question_type, label in QUESTION_TYPE_LABELS.items():
            self.type_combo.addItem(label, question_type)
        index = self.type_combo.findData(self.question.type)
        if index >= 0:
            self.type_combo.setCurrentIndex(index)
        self.type_combo.currentIndexChanged.connect(self._rebuild_options)
        top_row.addWidget(self.type_combo, 1)

        delete_button = QPushButton("🗑️")
        delete_button.setObjectName("IconButton")
        delete_button.clicked.connect(lambda: on_delete(self))
        top_row.addWidget(delete_button)
        layout.addLayout(top_row)

        self.prompt_input = QPlainTextEdit(self.question.prompt)
        self.prompt_input.setPlaceholderText("Escribe el enunciado de la pregunta…")
        self.prompt_input.setFixedHeight(56)
        layout.addWidget(self.prompt_input)

        self.options_container = QVBoxLayout()
        layout.addLayout(self.options_container)

        add_option_button = QPushButton("＋ Agregar opción")
        add_option_button.clicked.connect(self._add_empty_option)
        layout.addWidget(add_option_button)
        self._add_option_button = add_option_button

        self.explanation_input = QLineEdit(self.question.explanation)
        self.explanation_input.setPlaceholderText("Explicación / retroalimentación (opcional)")
        layout.addWidget(self.explanation_input)

        points_row = QHBoxLayout()
        points_row.addWidget(QLabel("Puntos:"))
        self.points_spin = QDoubleSpinBox()
        self.points_spin.setRange(0.5, 100)
        self.points_spin.setValue(self.question.points or 1.0)
        points_row.addWidget(self.points_spin)
        points_row.addStretch()
        layout.addLayout(points_row)

        self._rebuild_options()

    def _current_type(self) -> QuestionType:
        return self.type_combo.currentData()

    def _clear_options(self) -> None:
        while self.options_container.count():
            item = self.options_container.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._option_inputs.clear()
        self._correct_checks.clear()

    def _rebuild_options(self) -> None:
        self._clear_options()
        question_type = self._current_type()

        if question_type == QuestionType.TRUE_FALSE:
            self._add_option_button.hide()
            for value in ("Verdadero", "Falso"):
                self._add_option_row(value, checked=value in self.question.correct, deletable=False)
        elif question_type == QuestionType.SHORT_ANSWER:
            self._add_option_button.setText("＋ Agregar respuesta aceptada")
            self._add_option_button.show()
            for value in (self.question.correct or [""]):
                self._add_option_row(str(value), checked=True, is_short_answer=True)
        elif question_type == QuestionType.MATCHING:
            self._add_option_button.setText("＋ Agregar par")
            self._add_option_button.show()
            pairs = self.question.options or [{"left": "", "right": ""}]
            for pair in pairs:
                self._add_matching_row(pair.get("left", ""), pair.get("right", ""))
        else:
            self._add_option_button.setText("＋ Agregar opción")
            self._add_option_button.show()
            options = self.question.options or ["", ""]
            for value in options:
                checked = value in self.question.correct
                self._add_option_row(str(value), checked=checked)

    def _add_empty_option(self) -> None:
        question_type = self._current_type()
        if question_type == QuestionType.MATCHING:
            self._add_matching_row("", "")
        elif question_type == QuestionType.SHORT_ANSWER:
            self._add_option_row("", checked=True, is_short_answer=True)
        else:
            self._add_option_row("", checked=False)

    def _add_option_row(self, text: str, checked: bool, deletable: bool = True, is_short_answer: bool = False) -> None:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)

        check = QCheckBox()
        check.setChecked(checked)
        check.setToolTip("Marcar como respuesta correcta")
        if not is_short_answer:
            row_layout.addWidget(check)
        self._correct_checks.append(check)

        edit = QLineEdit(text)
        edit.setPlaceholderText("Respuesta aceptada" if is_short_answer else "Texto de la opción")
        row_layout.addWidget(edit, 1)
        self._option_inputs.append(edit)

        if deletable:
            remove_button = QPushButton("✕")
            remove_button.setObjectName("IconButton")
            remove_button.setFixedSize(24, 24)
            remove_button.clicked.connect(lambda: (row.deleteLater(), self._option_inputs.remove(edit), self._correct_checks.remove(check)))
            row_layout.addWidget(remove_button)

        self.options_container.addWidget(row)

    def _add_matching_row(self, left: str, right: str) -> None:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        left_edit = QLineEdit(left)
        left_edit.setPlaceholderText("Columna izquierda")
        right_edit = QLineEdit(right)
        right_edit.setPlaceholderText("Columna derecha (coincide con)")
        row_layout.addWidget(left_edit)
        row_layout.addWidget(QLabel("↔"))
        row_layout.addWidget(right_edit)
        remove_button = QPushButton("✕")
        remove_button.setObjectName("IconButton")
        remove_button.setFixedSize(24, 24)
        remove_button.clicked.connect(lambda: row.deleteLater())
        row_layout.addWidget(remove_button)
        row.left_edit = left_edit  # type: ignore[attr-defined]
        row.right_edit = right_edit  # type: ignore[attr-defined]
        self.options_container.addWidget(row)

    def to_question(self, order: int) -> Question:
        question_type = self._current_type()
        prompt = self.prompt_input.toPlainText().strip()

        if question_type == QuestionType.MATCHING:
            options = []
            for i in range(self.options_container.count()):
                row = self.options_container.itemAt(i).widget()
                if hasattr(row, "left_edit"):
                    options.append({"left": row.left_edit.text(), "right": row.right_edit.text()})  # type: ignore[attr-defined]
            correct = options
        elif question_type == QuestionType.SHORT_ANSWER:
            options = []
            correct = [edit.text() for edit in self._option_inputs if edit.text().strip()]
        else:
            options = [edit.text() for edit in self._option_inputs]
            correct = [
                edit.text()
                for edit, check in zip(self._option_inputs, self._correct_checks)
                if check.isChecked()
            ]

        return Question(
            question_id=self.question.question_id,
            type=question_type,
            prompt=prompt,
            options=options,
            correct=correct,
            explanation=self.explanation_input.text(),
            points=self.points_spin.value(),
            order=order,
        )


class QuizEditorView(QWidget):
    """Editor visual completo de quizzes: preguntas ilimitadas y configuración."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.quiz_repo = QuizRepository()
        self.quiz: Optional[Quiz] = None
        self._question_cards: list[QuestionEditorCard] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Título del quiz")
        header.addWidget(self.title_input, 1)
        save_button = QPushButton("Guardar quiz")
        save_button.setObjectName("PrimaryButton")
        save_button.clicked.connect(self.save)
        header.addWidget(save_button)
        layout.addLayout(header)

        settings_row = QHBoxLayout()
        settings_row.addWidget(QLabel("Puntaje mínimo (%):"))
        self.min_score_spin = QSpinBox()
        self.min_score_spin.setRange(0, 100)
        self.min_score_spin.setValue(60)
        settings_row.addWidget(self.min_score_spin)

        settings_row.addWidget(QLabel("Intentos máximos (0 = ilimitado):"))
        self.max_attempts_spin = QSpinBox()
        self.max_attempts_spin.setRange(0, 50)
        settings_row.addWidget(self.max_attempts_spin)

        self.shuffle_questions_check = QCheckBox("Mezclar preguntas")
        self.shuffle_answers_check = QCheckBox("Mezclar respuestas")
        settings_row.addWidget(self.shuffle_questions_check)
        settings_row.addWidget(self.shuffle_answers_check)
        settings_row.addStretch()
        layout.addLayout(settings_row)

        add_question_button = QPushButton("＋ Agregar pregunta")
        add_question_button.setObjectName("PrimaryButton")
        add_question_button.clicked.connect(lambda: self._add_question(Question(type=QuestionType.SINGLE_CHOICE, prompt="")))
        layout.addWidget(add_question_button)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll, 1)

        self.questions_container = QWidget()
        self.questions_layout = QVBoxLayout(self.questions_container)
        self.questions_layout.setSpacing(12)
        self.questions_layout.addStretch()
        scroll.setWidget(self.questions_container)

    def load_quiz(self, quiz: Quiz) -> None:
        self.quiz = quiz
        self.title_input.setText(quiz.title)
        self.min_score_spin.setValue(int(quiz.settings.min_score_percent))
        self.max_attempts_spin.setValue(quiz.settings.max_attempts)
        self.shuffle_questions_check.setChecked(quiz.settings.shuffle_questions)
        self.shuffle_answers_check.setChecked(quiz.settings.shuffle_answers)

        for card in self._question_cards:
            card.deleteLater()
        self._question_cards.clear()

        for question in sorted(quiz.questions, key=lambda q: q.order):
            self._add_question(question)

    def _add_question(self, question: Question) -> None:
        card = QuestionEditorCard(question, on_delete=self._remove_question)
        self._question_cards.append(card)
        self.questions_layout.insertWidget(self.questions_layout.count() - 1, card)

    def _remove_question(self, card: QuestionEditorCard) -> None:
        self._question_cards.remove(card)
        card.deleteLater()

    def save(self) -> None:
        if not self.quiz:
            return
        self.quiz.title = self.title_input.text().strip() or "Quiz sin título"
        self.quiz.settings.min_score_percent = self.min_score_spin.value()
        self.quiz.settings.max_attempts = self.max_attempts_spin.value()
        self.quiz.settings.shuffle_questions = self.shuffle_questions_check.isChecked()
        self.quiz.settings.shuffle_answers = self.shuffle_answers_check.isChecked()
        self.quiz.questions = [card.to_question(order=i) for i, card in enumerate(self._question_cards)]
        self.quiz_repo.replace(self.quiz)
        notify(f"Quiz «{self.quiz.title}» guardado", "success")
