from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from services.course_export_service import CourseExportService, ExportResult


class ExportWorker(QThread):
    """
    Ejecuta `CourseExportService.export(...)` en un hilo aparte para no
    congelar la interfaz mientras se copian los archivos multimedia, y
    reenvía el progreso real (archivos copiados / total) vía señal Qt.
    """

    progress = Signal(int, int, str)
    finished_ok = Signal(object)  # ExportResult
    failed = Signal(str)

    def __init__(self, scope: str, target_id: str, destination_dir: Path, as_zip: bool, parent=None) -> None:
        super().__init__(parent)
        self.scope = scope
        self.target_id = target_id
        self.destination_dir = destination_dir
        self.as_zip = as_zip

    def run(self) -> None:  # noqa: D102
        try:
            service = CourseExportService()
            result: ExportResult = service.export(
                self.scope,
                self.target_id,
                self.destination_dir,
                self.as_zip,
                progress_callback=lambda done, total, message: self.progress.emit(done, total, message),
            )
            self.finished_ok.emit(result)
        except Exception as exc:  # noqa: BLE001 - se reporta cualquier fallo al llamador
            self.failed.emit(str(exc))
