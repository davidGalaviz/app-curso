from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import QFileDialog, QMessageBox, QProgressDialog, QWidget

from models.course import Course
from services.course_export_service import CourseExportService
from ui.dialogs.course_picker import pick_course
from ui.widgets.toast import notify
from ui.workers.export_worker import ExportWorker
from ui.workers.import_worker import ImportWorker

SCOPE_LABELS = {"course": "curso", "section": "sección", "lesson": "lección"}


def _format_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def export_course_dialog(parent: QWidget, course: Course) -> None:
    export_node_dialog(parent, "course", course.id, course.title)


def export_node_dialog(parent: QWidget, scope: str, target_id: str, display_title: str) -> None:
    """
    Verifica integridad (qué archivos existen, cuáles faltan, tamaño
    total) ANTES de copiar nada, pide confirmación con ese resumen, y
    luego exporta en segundo plano con una barra de progreso real.
    """
    try:
        preflight = CourseExportService().preflight(scope, target_id)
    except Exception as exc:  # noqa: BLE001
        QMessageBox.critical(parent, "Error al preparar la exportación", str(exc))
        return

    scope_label = SCOPE_LABELS.get(scope, scope)
    summary_lines = [
        f"Se exportará {scope_label} «{display_title}».",
        "",
        f"Lecciones: {preflight.lesson_count}   ·   Quizzes: {preflight.quiz_count}",
        f"Archivos multimedia encontrados: {len(preflight.existing_files)} ({_format_size(preflight.existing_size_bytes)})",
    ]
    if preflight.missing_files:
        summary_lines.append("")
        summary_lines.append(f"⚠️ {len(preflight.missing_files)} archivo(s) ya no están en su ruta original y se omitirán:")
        summary_lines.extend(f"  • {path}" for path in preflight.missing_files[:8])
        if len(preflight.missing_files) > 8:
            summary_lines.append(f"  … y {len(preflight.missing_files) - 8} más")

    box = QMessageBox(parent)
    box.setWindowTitle("Verificación antes de exportar")
    box.setText("\n".join(summary_lines))
    zip_button = box.addButton("Exportar como .zip", QMessageBox.AcceptRole)
    folder_button = box.addButton("Exportar como carpeta", QMessageBox.ActionRole)
    box.addButton("Cancelar", QMessageBox.RejectRole)
    box.exec()

    clicked = box.clickedButton()
    if clicked not in (zip_button, folder_button):
        return
    as_zip = clicked is zip_button

    destination_dir = QFileDialog.getExistingDirectory(parent, "Elegir carpeta destino para la exportación")
    if not destination_dir:
        return

    _run_export_with_progress(parent, scope, target_id, Path(destination_dir), as_zip, display_title)


def _run_export_with_progress(
    parent: QWidget, scope: str, target_id: str, destination_dir: Path, as_zip: bool, display_title: str
) -> None:
    progress_dialog = QProgressDialog(f"Exportando «{display_title}»…", None, 0, 100, parent)
    progress_dialog.setWindowTitle("Exportando")
    progress_dialog.setCancelButton(None)
    progress_dialog.setMinimumDuration(0)
    progress_dialog.setAutoClose(False)
    progress_dialog.setValue(0)

    worker = ExportWorker(scope, target_id, destination_dir, as_zip, parent)

    def on_progress(done: int, total: int, message: str) -> None:
        percent = int((done / total) * 100) if total else 0
        progress_dialog.setValue(min(percent, 100))
        progress_dialog.setLabelText(message)

    def on_finished(result) -> None:
        progress_dialog.close()
        notify(f"«{result.title}» exportado", "success")
        message = f"Guardado en:\n{result.output_path}\n\nArchivos multimedia incluidos: {result.media_files_copied}"
        if result.warnings:
            message += "\n\nAvisos:\n- " + "\n- ".join(result.warnings)
        QMessageBox.information(parent, "Exportación completa", message)

    def on_failed(error_message: str) -> None:
        progress_dialog.close()
        QMessageBox.critical(parent, "Error al exportar", error_message)

    worker.progress.connect(on_progress)
    worker.finished_ok.connect(on_finished)
    worker.failed.connect(on_failed)
    # Mantiene una referencia viva mientras corre, para que no se recolecte a mitad de camino.
    parent._active_export_worker = worker  # type: ignore[attr-defined]
    worker.start()
    progress_dialog.exec()


def import_course_dialog(parent: QWidget) -> Optional[Course]:
    """
    Pregunta el origen (.zip o carpeta), inspecciona el paquete para
    saber si es un curso completo o contenido parcial (sección/lección
    -- en cuyo caso pide elegir un curso destino), e importa en
    segundo plano con una barra de progreso real.
    """
    box = QMessageBox(parent)
    box.setWindowTitle("Importar curso")
    box.setText("¿Desde dónde quieres importar?")
    zip_button = box.addButton("Desde un archivo .zip", QMessageBox.AcceptRole)
    folder_button = box.addButton("Desde una carpeta", QMessageBox.ActionRole)
    box.addButton("Cancelar", QMessageBox.RejectRole)
    box.exec()

    clicked = box.clickedButton()
    if clicked not in (zip_button, folder_button):
        return None

    if clicked is zip_button:
        file_path, _ = QFileDialog.getOpenFileName(
            parent, "Elegir paquete de curso", filter="Paquete de curso (*.zip)"
        )
        if not file_path:
            return None
        source_path = Path(file_path)
    else:
        folder_path = QFileDialog.getExistingDirectory(parent, "Elegir carpeta del curso exportado")
        if not folder_path:
            return None
        source_path = Path(folder_path)

    from services.course_import_service import CourseImportError, CourseImportService

    try:
        preview = CourseImportService().preview(source_path)
    except CourseImportError as exc:
        QMessageBox.critical(parent, "Paquete inválido", str(exc))
        return None
    except Exception as exc:  # noqa: BLE001
        QMessageBox.critical(parent, "Error al leer el paquete", str(exc))
        return None

    target_course_id: Optional[str] = None
    if preview.scope != "course":
        scope_label = SCOPE_LABELS.get(preview.scope, preview.scope)
        target_course_id = pick_course(
            parent, f"Este paquete contiene {scope_label} «{preview.title}». ¿En qué curso quieres importarla?"
        )
        if not target_course_id:
            return None

    return _run_import_with_progress(parent, source_path, target_course_id, preview.title)


def _run_import_with_progress(
    parent: QWidget, source_path: Path, target_course_id: Optional[str], display_title: str
) -> Optional[Course]:
    progress_dialog = QProgressDialog(f"Importando «{display_title}»…", None, 0, 100, parent)
    progress_dialog.setWindowTitle("Importando")
    progress_dialog.setCancelButton(None)
    progress_dialog.setMinimumDuration(0)
    progress_dialog.setAutoClose(False)
    progress_dialog.setValue(0)

    result_holder: dict = {}

    worker = ImportWorker(source_path, target_course_id, parent)

    def on_progress(done: int, total: int, message: str) -> None:
        percent = int((done / total) * 100) if total else 0
        progress_dialog.setValue(min(percent, 100))
        progress_dialog.setLabelText(message)

    def on_finished(result) -> None:
        progress_dialog.close()
        result_holder["result"] = result
        notify(f"«{result.course_title}» importado", "success")
        if result.warnings:
            QMessageBox.warning(
                parent,
                "Importado con avisos",
                f"«{result.course_title}» se importó, pero algunos archivos no se pudieron incluir:\n\n- "
                + "\n- ".join(result.warnings),
            )

    def on_failed(error_message: str) -> None:
        progress_dialog.close()
        QMessageBox.critical(parent, "Error al importar", error_message)

    worker.progress.connect(on_progress)
    worker.finished_ok.connect(on_finished)
    worker.failed.connect(on_failed)
    parent._active_import_worker = worker  # type: ignore[attr-defined]
    worker.start()
    progress_dialog.exec()

    result = result_holder.get("result")
    if result is None:
        return None

    from services.course_service import CourseService

    return CourseService().course_repo.find_by_id(result.course_id)
