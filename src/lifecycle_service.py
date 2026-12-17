from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from infrai_client import InfraiClient


@dataclass(frozen=True)
class GameObject:
    key: str
    kind: str
    created_at: datetime


TTL_DAYS = {"player_asset": 30, "live_event": 3, "moderation_queue": 14}


def expires_at(obj: GameObject) -> datetime:
    return obj.created_at + timedelta(days=TTL_DAYS[obj.kind])


def objects_to_expire(objects: list[GameObject], now: datetime) -> list[GameObject]:
    return [obj for obj in objects if expires_at(obj) <= now]


class GameLifecycle:
    def __init__(self, client: InfraiClient, bucket: str = "game-throwaways") -> None:
        self.client = client
        self.bucket = bucket

    def configure(self, sweep_url: str) -> Any:
        self.client.create_bucket(self.bucket)
        self.client.set_lifecycle(self.bucket, max(TTL_DAYS.values()))
        return self.client.create_sweep(sweep_url)

    def sweep(self, now: datetime) -> list[str]:
        listing = self.client.list_objects(self.bucket) or {}
        keys = listing.get("items", [])
        expired: list[str] = []
        for item in keys:
            key = item["key"]
            kind = key.split("/", 1)[0]
            created = datetime.fromisoformat(item["created_at"]).astimezone(timezone.utc)
            obj = GameObject(key, kind, created)
            if obj in objects_to_expire([obj], now):
                self.client.delete_object(self.bucket, key)
                expired.append(key)
        return expired
