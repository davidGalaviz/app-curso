from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Generic, Optional, TypeVar

from database.connection import get_database
from database.json_store import Collection

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """
    Repositorio genérico con operaciones CRUD comunes.

    Las subclases solo necesitan definir `collection_name` y los
    métodos `_to_model` / `_to_document` (delegados normalmente a los
    `from_dict` / `to_dict` de cada modelo).
    """

    collection_name: str = ""
    # Colecciones con papelera (Section/Lesson/Quiz) sobreescriben esto en True.
    supports_trash: bool = False

    @property
    def collection(self) -> Collection:
        return get_database()[self.collection_name]

    def _to_model(self, document: dict[str, Any]) -> T:
        raise NotImplementedError

    def _to_document(self, model: T) -> dict[str, Any]:
        raise NotImplementedError

    def insert(self, model: T) -> str:
        """
        Inserta un documento nuevo. Si `model.id` ya trae un valor
        (por ejemplo, al importar un curso exportado, donde los IDs se
        recalculan de antemano para mantener las relaciones entre
        curso/secciones/lecciones/quizzes), se respeta ese id en vez de
        generar uno nuevo. Si `model.id` es None, el almacenamiento
        genera uno automáticamente.
        """
        document = self._to_document(model)
        result = self.collection.insert_one(document)
        return result.inserted_id

    def update(self, item_id: str, updates: dict[str, Any]) -> bool:
        result = self.collection.update_one({"_id": item_id}, {"$set": updates})
        return result.modified_count > 0

    def replace(self, model: T) -> bool:
        document = self._to_document(model)
        item_id = document.pop("_id", None)
        if item_id is None:
            raise ValueError("No se puede reemplazar un documento sin _id")
        result = self.collection.replace_one({"_id": item_id}, document)
        return result.modified_count > 0

    def delete(self, item_id: str) -> bool:
        """Elimina el documento de forma permanente (sin pasar por la papelera)."""
        result = self.collection.delete_one({"_id": item_id})
        return result.deleted_count > 0

    def soft_delete(self, item_id: str) -> bool:
        """Mueve el documento a la papelera (marca `deleted_at`, no lo borra)."""
        return self.update(item_id, {"deleted_at": datetime.now(timezone.utc)})

    def restore(self, item_id: str) -> bool:
        """Saca el documento de la papelera."""
        return self.update(item_id, {"deleted_at": None})

    def find_by_id(self, item_id: str) -> Optional[T]:
        document = self.collection.find_one({"_id": item_id})
        return self._to_model(document) if document else None

    def find_many(self, query: dict[str, Any], sort: Optional[list[tuple]] = None) -> list[T]:
        cursor = self.collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        return [self._to_model(doc) for doc in cursor]

    def find_trashed(self, extra_query: Optional[dict[str, Any]] = None) -> list[T]:
        query: dict[str, Any] = {"deleted_at": {"$ne": None}}
        if extra_query:
            query.update(extra_query)
        return self.find_many(query, sort=[("deleted_at", -1)])

    def count(self, query: dict[str, Any]) -> int:
        return self.collection.count_documents(query)
