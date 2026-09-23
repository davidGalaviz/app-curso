"""
Motor de almacenamiento basado en archivos JSON.

Reemplaza a MongoDB como backend de persistencia. Cada "colección"
(courses, sections, lessons, quizzes, progress, settings) se guarda
como un archivo `<nombre>.json` independiente dentro del directorio
configurado en `config.DATA_DIR`.

Se implementa un subconjunto pequeño y deliberado de la API de
`pymongo.Collection` (find_one, find, insert_one, update_one,
replace_one, delete_one, delete_many, count_documents, create_index)
para que los repositorios existentes no necesiten reescribirse desde
cero: solo cambia de dónde viene la `Collection`.

No está pensado para grandes volúmenes de datos ni para acceso
concurrente multi-proceso; para una app de escritorio personal de un
solo usuario, cargar cada colección completa en memoria y persistirla
en cada escritura es simple, robusto y fácil de inspeccionar/respaldar
(son archivos de texto plano).
"""

from __future__ import annotations

import copy
import json
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional


def new_id() -> str:
    """Genera un identificador único como string (reemplazo de ObjectId)."""
    return uuid.uuid4().hex


# --- Serialización JSON con soporte de datetime ---

_DATE_MARKER = "$date"


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return {_DATE_MARKER: value.isoformat()}
    raise TypeError(f"Objeto no serializable a JSON: {type(value)!r}")


def _json_object_hook(raw: dict) -> Any:
    if set(raw.keys()) == {_DATE_MARKER}:
        return datetime.fromisoformat(raw[_DATE_MARKER])
    return raw


# --- Resultados de operaciones (imitan la API de pymongo) ---


class InsertOneResult:
    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class UpdateResult:
    def __init__(self, matched_count: int, modified_count: int, upserted_id: Optional[str] = None) -> None:
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id


class DeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


# --- Motor de consultas (subconjunto de operadores de MongoDB) ---


def _matches(document: dict, query: dict) -> bool:
    for field, condition in query.items():
        value = document.get(field)
        if isinstance(condition, dict) and any(k.startswith("$") for k in condition):
            for operator, operand in condition.items():
                if operator == "$options":
                    continue  # se procesa junto con $regex
                if operator == "$regex":
                    options = condition.get("$options", "")
                    flags = re.IGNORECASE if "i" in options else 0
                    if not re.search(operand, str(value or ""), flags):
                        return False
                elif operator == "$gte":
                    if value is None or value < operand:
                        return False
                elif operator == "$lte":
                    if value is None or value > operand:
                        return False
                elif operator == "$gt":
                    if value is None or not (value > operand):
                        return False
                elif operator == "$lt":
                    if value is None or not (value < operand):
                        return False
                elif operator == "$in":
                    if value not in operand:
                        return False
                elif operator == "$ne":
                    if value == operand:
                        return False
                else:
                    raise NotImplementedError(f"Operador de consulta no soportado: {operator}")
        else:
            if value != condition:
                return False
    return True


def _apply_update(document: dict, update: dict) -> None:
    for operator, payload in update.items():
        if operator == "$set":
            document.update(payload)
        else:
            raise NotImplementedError(f"Operador de actualización no soportado: {operator}")


def _sort_key(value: Any):
    # None siempre ordena al final, sin importar la dirección.
    return (value is None, value if value is not None else "")


class Cursor:
    """Envoltorio sobre una lista de documentos que imita el encadenamiento `.sort().limit()` de pymongo."""

    def __init__(self, documents: list[dict]) -> None:
        self._documents = documents

    def sort(self, key_or_list, direction: Optional[int] = None) -> "Cursor":
        if isinstance(key_or_list, str):
            keys = [(key_or_list, direction if direction is not None else 1)]
        else:
            keys = list(key_or_list)
        for field, dir_ in reversed(keys):
            self._documents.sort(key=lambda d: _sort_key(d.get(field)), reverse=(dir_ == -1))
        return self

    def limit(self, count: int) -> "Cursor":
        self._documents = self._documents[:count]
        return self

    def __iter__(self):
        return iter(self._documents)


class Collection:
    """Colección respaldada por una lista de documentos en memoria, persistida en un archivo JSON."""

    def __init__(self, store: "JsonStore", name: str) -> None:
        self._store = store
        self._name = name

    @property
    def _documents(self) -> list[dict]:
        return self._store.data.setdefault(self._name, [])

    def create_index(self, *_args: Any, **_kwargs: Any) -> None:
        # No-op: no se necesitan índices para el volumen de datos de
        # una app de escritorio de un solo usuario.
        pass

    def insert_one(self, document: dict) -> InsertOneResult:
        document = copy.deepcopy(document)
        if not document.get("_id"):
            document["_id"] = new_id()
        self._documents.append(document)
        self._store.save(self._name)
        return InsertOneResult(document["_id"])

    def find_one(self, query: Optional[dict] = None, sort: Optional[list] = None) -> Optional[dict]:
        query = query or {}
        matches = [d for d in self._documents if _matches(d, query)]
        if sort:
            matches = list(Cursor(matches).sort(sort))
        return copy.deepcopy(matches[0]) if matches else None

    def find(self, query: Optional[dict] = None) -> Cursor:
        query = query or {}
        matches = [copy.deepcopy(d) for d in self._documents if _matches(d, query)]
        return Cursor(matches)

    def update_one(self, query: dict, update: dict, upsert: bool = False) -> UpdateResult:
        for document in self._documents:
            if _matches(document, query):
                _apply_update(document, update)
                self._store.save(self._name)
                return UpdateResult(1, 1)
        if upsert:
            new_document: dict = {}
            for field, value in query.items():
                if not isinstance(value, dict):
                    new_document[field] = value
            _apply_update(new_document, update)
            new_document.setdefault("_id", new_id())
            self._documents.append(new_document)
            self._store.save(self._name)
            return UpdateResult(0, 0, upserted_id=new_document["_id"])
        return UpdateResult(0, 0)

    def replace_one(self, query: dict, replacement: dict) -> UpdateResult:
        for index, document in enumerate(self._documents):
            if _matches(document, query):
                new_document = copy.deepcopy(replacement)
                new_document["_id"] = document["_id"]
                self._documents[index] = new_document
                self._store.save(self._name)
                return UpdateResult(1, 1)
        return UpdateResult(0, 0)

    def delete_one(self, query: dict) -> DeleteResult:
        for index, document in enumerate(self._documents):
            if _matches(document, query):
                del self._documents[index]
                self._store.save(self._name)
                return DeleteResult(1)
        return DeleteResult(0)

    def delete_many(self, query: dict) -> DeleteResult:
        kept = [d for d in self._documents if not _matches(d, query)]
        removed = len(self._documents) - len(kept)
        self._documents[:] = kept
        if removed:
            self._store.save(self._name)
        return DeleteResult(removed)

    def count_documents(self, query: dict) -> int:
        return sum(1 for d in self._documents if _matches(d, query))


class JsonStore:
    """
    "Base de datos" respaldada por archivos JSON. Cada colección vive
    en memoria (`self.data[nombre]`) y se reescribe en disco por
    completo tras cada operación que la modifica, usando escritura
    atómica (archivo temporal + reemplazo) para evitar corromper los
    datos si la app se cierra a mitad de una escritura.
    """

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data: dict[str, list[dict]] = {}
        self._lock = threading.Lock()
        self._load_all()

    def _collection_path(self, name: str) -> Path:
        return self.data_dir / f"{name}.json"

    def _load_all(self) -> None:
        for path in self.data_dir.glob("*.json"):
            self.data[path.stem] = self._read_file(path)

    @staticmethod
    def _read_file(path: Path) -> list[dict]:
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file, object_hook=_json_object_hook)
        except (OSError, json.JSONDecodeError):
            return []

    def save(self, name: str) -> None:
        with self._lock:
            path = self._collection_path(name)
            tmp_path = path.with_suffix(".json.tmp")
            with open(tmp_path, "w", encoding="utf-8") as file:
                json.dump(self.data.get(name, []), file, default=_json_default, ensure_ascii=False, indent=2)
            tmp_path.replace(path)

    def __getitem__(self, name: str) -> Collection:
        self.data.setdefault(name, [])
        return Collection(self, name)

    def __getattr__(self, name: str) -> Collection:
        # Permite `db.courses` además de `db["courses"]`, como pymongo.
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]


# --- Helpers públicos de lectura/escritura JSON ---
#
# Reutilizan la misma serialización con soporte de `datetime` que usan
# las colecciones internas. Pensados para otras partes de la app que
# necesitan leer/escribir JSON "sueltos" fuera de una colección, como
# el manifiesto de exportación/importación de cursos.


def write_json_file(path: Path, data: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, default=_json_default, ensure_ascii=False, indent=2)
    tmp_path.replace(path)


def read_json_file(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file, object_hook=_json_object_hook)
