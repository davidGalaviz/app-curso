"""
Punto de entrada de Personal LMS.

Ejecutar con:  python main.py

Los datos se guardan localmente como archivos JSON en `config.DATA_DIR`
(por defecto, una carpeta `data/` junto al código; configurable con la
variable de entorno LMS_DATA_DIR). No se requiere ningún servidor de
base de datos externo.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from config import config
from database.connection import LocalConnection, StorageConnectionError


def load_default_stylesheet(app: QApplication) -> None:
    """
    Aplica el tema oscuro como estilo inicial, antes incluso de
    inicializar el almacenamiento, para que cualquier diálogo
    (incluido el de error) ya se vea con la apariencia moderna de la app.
    """
    try:
        with open(config.THEME_QSS_PATH, "r", encoding="utf-8") as file:
            app.setStyleSheet(file.read())
    except OSError:
        pass  # La app sigue funcionando con el estilo por defecto de Qt.


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName(config.APP_ORG)
    load_default_stylesheet(app)

    try:
        LocalConnection.instance().connect()
    except StorageConnectionError as exc:
        QMessageBox.critical(
            None,
            "No se pudo inicializar el almacenamiento local",
            f"{exc}\n\nVerifica que la aplicación tenga permisos de escritura en "
            f"'{config.DATA_DIR}', o define la variable de entorno LMS_DATA_DIR "
            f"apuntando a otra carpeta.",
        )
        return 1

    # Una vez inicializado el almacenamiento, se puede leer la
    # preferencia de tema guardada por el usuario y aplicarla.
    from ui.theme import theme_manager

    theme_manager.apply_theme(theme_manager.get_current_theme())

    # Import diferido: la ventana principal depende de módulos que a su
    # vez asumen que el almacenamiento local ya está inicializado.
    from ui.windows.main_window import MainWindow

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
