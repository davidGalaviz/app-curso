"""
Punto de entrada de Personal LMS.

Ejecutar con:  python main.py

Requiere una instancia de MongoDB accesible (ver config.py / variables
de entorno LMS_MONGO_URI y LMS_MONGO_DB). Si MongoDB no está
disponible, se muestra un diálogo de error en vez de fallar en seco.
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from config import config
from database.connection import MongoConnection, MongoConnectionError


def load_stylesheet(app: QApplication) -> None:
    try:
        with open(config.THEME_QSS_PATH, "r", encoding="utf-8") as file:
            app.setStyleSheet(file.read())
    except OSError:
        pass  # La app sigue funcionando con el estilo por defecto de Qt.


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName(config.APP_ORG)
    load_stylesheet(app)

    try:
        MongoConnection.instance().connect()
    except MongoConnectionError as exc:
        QMessageBox.critical(
            None,
            "No se pudo conectar a MongoDB",
            f"{exc}\n\nVerifica que MongoDB esté en ejecución y que la variable "
            f"de entorno LMS_MONGO_URI (opcional) apunte a la instancia correcta.",
        )
        return 1

    # Import diferido: la ventana principal depende de módulos que a su
    # vez asumen una conexión a Mongo ya disponible.
    from ui.windows.main_window import MainWindow

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
