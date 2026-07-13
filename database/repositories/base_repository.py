from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

from bson import ObjectId
from pymongo.collection import Collection

from database.connection import get_database

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """
    Repositorio genérico con operaciones CRUD comunes.

    Las subclases solo necesitan definir `collection_name` y los
    métodos `_to_model` / `_to_document` (delegados normalmente a los
    `from_dict` / `to_dict` de cada modelo).
    """

    collection_name: str = ""

    @property
    def collection(self) -> Collection:
        return get_database()[self.collection_name]

    def _to_model(self, document: dict[str, Any]) -> T:
        raise NotImplementedError

    def _to_document(self, model: T) -> dict[str, Any]:
        raise NotImplementedError

    def insert(self, model: T) -> ObjectId:
        document = self._to_document(model)
        document.pop("_id", None)
        result = self.collection.insert_one(document)
        return result.inserted_id

    def update(self, item_id: ObjectId, updates: dict[str, Any]) -> bool:
        result = self.collection.update_one({"_id": item_id}, {"$set": updates})
        return result.modified_count > 0

    def replace(self, model: T) -> bool:
        document = self._to_document(model)
        item_id = document.pop("_id", None)
        if item_id is None:
            raise ValueError("No se puede reemplazar un documento sin _id")
        result = self.collection.replace_one({"_id": item_id}, document)
        return result.modified_count > 0

    def delete(self, item_id: ObjectId) -> bool:
        result = self.collection.delete_one({"_id": item_id})
        return result.deleted_count > 0

    def find_by_id(self, item_id: ObjectId) -> Optional[T]:
        document = self.collection.find_one({"_id": item_id})
        return self._to_model(document) if document else None

    def find_many(self, query: dict[str, Any], sort: Optional[list[tuple]] = None) -> list[T]:
        cursor = self.collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        return [self._to_model(doc) for doc in cursor]

    def count(self, query: dict[str, Any]) -> int:
        return self.collection.count_documents(query)
