from __future__ import annotations

from typing import Any

from database.connection import get_database
from config import config


class SettingsRepository:
    """
    Colección `settings` como almacén clave/valor genérico:
    { "key": "daily_goal_minutes", "value": 30 }
    """

    collection_name = "settings"

    @property
    def collection(self):
        return get_database()[self.collection_name]

    def get(self, key: str, default: Any = None) -> Any:
        document = self.collection.find_one({"key": key})
        return document["value"] if document else default

    def set(self, key: str, value: Any) -> None:
        self.collection.update_one({"key": key}, {"$set": {"value": value}}, upsert=True)

    def get_daily_goal_minutes(self) -> int:
        return self.get("daily_goal_minutes", config.DEFAULT_DAILY_GOAL_MINUTES)

    def set_daily_goal_minutes(self, minutes: int) -> None:
        self.set("daily_goal_minutes", minutes)
