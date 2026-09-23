from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal

from services.course_import_service import CourseImportService, ImportResult


class ImportWorker(QThread):
    """Ejecuta `CourseImportService.import_course(...)` en un hilo aparte, con progreso real."""

    progress = Signal(int, int, str)
    finished_ok = Signal(object)  # ImportResult
    failed = Signal(str)

    def __init__(self, source_path: Path, target_course_id: Optional[str], parent=None) -> None:
        super().__init__(parent)
        self.source_path = source_path
        self.target_course_id = target_course_id

    def run(self) -> None:  # noqa: D102
        try:
            service = CourseImportService()
            result: ImportResult = service.import_course(
                self.source_path,
                target_course_id=self.target_course_id,
                progress_callback=lambda done, total, message: self.progress.emit(done, total, message),
            )
            self.finished_ok.emit(result)
        except Exception as exc:  # noqa: BLE001 - se reporta cualquier fallo al llamador
            self.failed.emit(str(exc))
