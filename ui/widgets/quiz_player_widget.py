from __future__ import annotations

from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from services.progress_service import ProgressService
from services.quiz_service import QuizService
from ui.widgets.quiz_widgets import QuestionAnswerWidget
from ui.widgets.toast import notify


class QuizPlayerWidget(QWidget):
    """Presenta un quiz al estudiante y califica su intento."""

    def __init__(self, progress_service: ProgressService, parent=None) -> None:
        super().__init__(parent)
        self.progress_service = progress_service
        self.quiz = None
        self.course_id = None
        self._answer_widgets: list[QuestionAnswerWidget] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        self.title_label = QLabel()
        self.title_label.setObjectName("TopBarTitle")
        layout.addWidget(self.title_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.questions_widget = QWidget()
        self.questions_layout = QVBoxLayout(self.questions_widget)
        self.questions_layout.setSpacing(14)
        scroll.setWidget(self.questions_widget)
        layout.addWidget(scroll, 1)

        self.submit_button = QPushButton("Enviar respuestas")
        self.submit_button.setObjectName("PrimaryButton")
        self.submit_button.clicked.connect(self._submit)
        layout.addWidget(self.submit_button)

        self.result_label = QLabel()
        self.result_label.setObjectName("CardSubtitle")
        layout.addWidget(self.result_label)

    def load_quiz(self, course_id: str, quiz) -> None:
        self.course_id = course_id
        self.quiz = quiz
        self.title_label.setText(quiz.title)
        self.result_label.setText("")

        while self.questions_layout.count():
            item = self.questions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._answer_widgets.clear()

        for index, question in enumerate(sorted(quiz.questions, key=lambda q: q.order), start=1):
            widget = QuestionAnswerWidget(question, index)
            self._answer_widgets.append(widget)
            self.questions_layout.addWidget(widget)

    def _submit(self) -> None:
        if not self.quiz:
            return
        answers = {w.question.question_id: w.get_answer() for w in self._answer_widgets}
        result = QuizService.grade_quiz(self.quiz, answers)
        self.progress_service.record_quiz_attempt(self.course_id, self.quiz.id, result.score_percent, result.passed)

        status = "✅ Aprobado" if result.passed else "❌ No aprobado"
        self.result_label.setText(
            f"{status} · Puntaje: {result.score_percent}% "
            f"({result.correct_count}/{result.total_count} correctas)"
        )
        notify(
            f"Quiz enviado · {result.score_percent}%",
            "success" if result.passed else "warning",
        )
