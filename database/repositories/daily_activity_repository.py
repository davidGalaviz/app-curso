from __future__ import annotations

from database.connection import get_database


class DailyActivityRepository:
    """
    Registro de minutos estudiados por día (colección `daily_activity`,
    un documento por fecha: `{"_id": "2026-07-21", "seconds": 1234.5}`).

    Se guarda por separado del progreso por lección/quiz porque ese
    progreso acumula tiempo total "de siempre" en un solo número; este
    registro diario es lo que permite calcular rachas y tendencias por
    día de forma correcta.
    """

    collection_name = "daily_activity"

    @property
    def collection(self):
        return get_database()[self.collection_name]

    def add_seconds(self, date_str: str, seconds: float) -> None:
        if seconds <= 0:
            return
        existing = self.collection.find_one({"_id": date_str})
        current = existing.get("seconds", 0.0) if existing else 0.0
        self.collection.update_one(
            {"_id": date_str},
            {"$set": {"seconds": current + seconds}},
            upsert=True,
        )

    def get_all(self) -> dict[str, float]:
        return {doc["_id"]: doc.get("seconds", 0.0) for doc in self.collection.find({})}
