from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


from database.repositories.course_repository import CourseRepository
from database.repositories.lesson_repository import LessonRepository
from database.repositories.progress_repository import ProgressRepository
from database.repositories.quiz_repository import QuizRepository
from database.repositories.section_repository import SectionRepository
from models.course import Course
from models.lesson import Lesson
from models.quiz import Quiz
from models.section import Section


@dataclass
class TreeNode:
    """Nodo de árbol en memoria: representa un Section con sus hijos."""

    section: Section
    children: list["TreeNode"] = field(default_factory=list)
    lessons: list[Lesson] = field(default_factory=list)
    quizzes: list[Quiz] = field(default_factory=list)


class CourseService:
    """
    Servicio de más alto nivel para todo lo relacionado con la
    estructura de un curso: crear/editar/borrar cursos, construir el
    árbol jerárquico completo y calcular el progreso agregado.
    """

    def __init__(self) -> None:
        self.course_repo = CourseRepository()
        self.section_repo = SectionRepository()
        self.lesson_repo = LessonRepository()
        self.quiz_repo = QuizRepository()
        self.progress_repo = ProgressRepository()

    # --- Cursos ---

    def create_course(self, course: Course) -> str:
        return self.course_repo.insert(course)

    def update_course(self, course: Course) -> bool:
        return self.course_repo.replace(course)

    def delete_course(self, course_id: str) -> None:
        self.lesson_repo.collection.delete_many({"course_id": course_id})
        self.quiz_repo.collection.delete_many({"course_id": course_id})
        self.section_repo.collection.delete_many({"course_id": course_id})
        self.progress_repo.collection.delete_many({"course_id": course_id})
        self.course_repo.delete(course_id)

    def list_courses(self) -> list[Course]:
        return self.course_repo.get_all()

    # --- Árbol jerárquico ---

    def build_tree(self, course_id: str) -> list[TreeNode]:
        sections = self.section_repo.get_all_for_course(course_id)
        lessons = self.lesson_repo.get_by_course(course_id)
        quizzes = self.quiz_repo.get_by_course(course_id)

        nodes_by_id: dict[str, TreeNode] = {s.id: TreeNode(section=s) for s in sections}

        for lesson in lessons:
            node = nodes_by_id.get(lesson.section_id)
            if node:
                node.lessons.append(lesson)
        for quiz in quizzes:
            node = nodes_by_id.get(quiz.section_id)
            if node:
                node.quizzes.append(quiz)

        roots: list[TreeNode] = []
        for section in sections:
            node = nodes_by_id[section.id]
            node.lessons.sort(key=lambda l: l.order)
            node.quizzes.sort(key=lambda q: q.order)
            if section.parent_id is None:
                roots.append(node)
            else:
                parent = nodes_by_id.get(section.parent_id)
                if parent:
                    parent.children.append(node)

        def sort_recursive(node: TreeNode) -> None:
            node.children.sort(key=lambda n: n.section.order)
            for child in node.children:
                sort_recursive(child)

        roots.sort(key=lambda n: n.section.order)
        for root in roots:
            sort_recursive(root)

        return roots

    # --- Estructura ---

    def add_section(self, course_id: str, parent_id: Optional[str], title: str) -> str:
        order = self.section_repo.next_order(course_id, parent_id)
        section = Section(course_id=course_id, parent_id=parent_id, title=title, order=order)
        return self.section_repo.insert(section)

    def add_lesson(self, course_id: str, section_id: str, title: str) -> str:
        order = self.lesson_repo.next_order(section_id)
        lesson = Lesson(course_id=course_id, section_id=section_id, title=title, order=order)
        return self.lesson_repo.insert(lesson)

    def add_quiz(self, course_id: str, section_id: str, title: str) -> str:
        order = self.quiz_repo.next_order(section_id)
        quiz = Quiz(course_id=course_id, section_id=section_id, title=title, order=order)
        return self.quiz_repo.insert(quiz)

    def delete_section(self, course_id: str, section_id: str) -> None:
        """Borra una sección y toda su subestructura de forma PERMANENTE (usado al purgar la papelera)."""
        descendant_ids = self.section_repo.get_descendant_ids(course_id, section_id, include_deleted=True)
        all_ids = [section_id, *descendant_ids]
        self.lesson_repo.delete_by_section_ids(all_ids)
        self.quiz_repo.delete_by_section_ids(all_ids)
        self.section_repo.collection.delete_many({"_id": {"$in": all_ids}})

    def soft_delete_section(self, course_id: str, section_id: str) -> None:
        """Mueve una sección y toda su subestructura a la papelera (recuperable)."""
        descendant_ids = self.section_repo.get_descendant_ids(course_id, section_id)
        all_ids = [section_id, *descendant_ids]
        self.lesson_repo.soft_delete_by_section_ids(all_ids)
        self.quiz_repo.soft_delete_by_section_ids(all_ids)
        for sid in all_ids:
            self.section_repo.soft_delete(sid)

    def duplicate_lesson(self, lesson: Lesson) -> str:
        new_order = self.lesson_repo.next_order(lesson.section_id)
        duplicate = Lesson(
            course_id=lesson.course_id,
            section_id=lesson.section_id,
            title=f"{lesson.title} (copia)",
            description=lesson.description,
            blocks=lesson.blocks,
            order=new_order,
        )
        return self.lesson_repo.insert(duplicate)

    # --- Progreso agregado ---

    def recalculate_course_progress(self, course_id: str) -> float:
        lessons = self.lesson_repo.get_by_course(course_id)
        quizzes = self.quiz_repo.get_by_course(course_id)
        total_items = len(lessons) + len(quizzes)
        if total_items == 0:
            self.course_repo.update_progress_percent(course_id, 0.0)
            return 0.0

        progress_records = {p.item_id: p for p in self.progress_repo.get_all_for_course(course_id)}
        completed = 0
        for lesson in lessons:
            record = progress_records.get(lesson.id)
            if record and record.completed:
                completed += 1
        for quiz in quizzes:
            record = progress_records.get(quiz.id)
            if record and record.quiz_passed:
                completed += 1

        percent = round((completed / total_items) * 100, 1)
        self.course_repo.update_progress_percent(course_id, percent)
        return percent
