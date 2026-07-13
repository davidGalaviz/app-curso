"""
Gestión de la conexión a MongoDB.

Se implementa como singleton perezoso: la conexión real solo se abre
la primera vez que algo pide `MongoConnection.get_database()`.
"""

from __future__ import annotations

from typing import Optional

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from config import config


class MongoConnectionError(RuntimeError):
    """Se lanza cuando no es posible conectar a MongoDB."""


class MongoConnection:
    _instance: Optional["MongoConnection"] = None

    def __init__(self) -> None:
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None

    @classmethod
    def instance(cls) -> "MongoConnection":
        if cls._instance is None:
            cls._instance = MongoConnection()
        return cls._instance

    def connect(self) -> Database:
        if self._db is not None:
            return self._db
        try:
            self._client = MongoClient(
                config.MONGO_URI,
                serverSelectionTimeoutMS=5000,
            )
            # Fuerza la validación de la conexión.
            self._client.admin.command("ping")
            self._db = self._client[config.MONGO_DB_NAME]
            self._ensure_indexes(self._db)
            return self._db
        except PyMongoError as exc:
            raise MongoConnectionError(
                f"No se pudo conectar a MongoDB en '{config.MONGO_URI}': {exc}"
            ) from exc

    @staticmethod
    def _ensure_indexes(db: Database) -> None:
        """Crea índices necesarios para consultas frecuentes."""
        db.courses.create_index("title")
        db.sections.create_index([("course_id", 1), ("parent_id", 1), ("order", 1)])
        db.lessons.create_index("section_id")
        db.quizzes.create_index("section_id")
        db.progress.create_index([("course_id", 1), ("item_id", 1)], unique=True)
        db.progress.create_index("course_id")
        db.settings.create_index("key", unique=True)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None

    @property
    def is_connected(self) -> bool:
        return self._db is not None


def get_database() -> Database:
    """Punto de entrada rápido usado por los repositorios."""
    return MongoConnection.instance().connect()
