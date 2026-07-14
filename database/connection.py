"""
Gestión de la conexión al almacenamiento local (JSON).

Se implementa como singleton perezoso: el almacenamiento real solo se
inicializa la primera vez que algo pide `LocalConnection.get_database()`,
igual que antes se hacía con la conexión a MongoDB.
"""

from __future__ import annotations

from typing import Optional

from config import config
from database.json_store import JsonStore


class StorageConnectionError(RuntimeError):
    """Se lanza cuando no es posible inicializar el almacenamiento local."""


class LocalConnection:
    _instance: Optional["LocalConnection"] = None

    def __init__(self) -> None:
        self._store: Optional[JsonStore] = None

    @classmethod
    def instance(cls) -> "LocalConnection":
        if cls._instance is None:
            cls._instance = LocalConnection()
        return cls._instance

    def connect(self) -> JsonStore:
        if self._store is not None:
            return self._store
        try:
            self._store = JsonStore(config.DATA_DIR)
            return self._store
        except OSError as exc:
            raise StorageConnectionError(
                f"No se pudo inicializar el almacenamiento local en '{config.DATA_DIR}': {exc}"
            ) from exc

    def close(self) -> None:
        self._store = None

    @property
    def is_connected(self) -> bool:
        return self._store is not None


def get_database() -> JsonStore:
    """Punto de entrada rápido usado por los repositorios."""
    return LocalConnection.instance().connect()
