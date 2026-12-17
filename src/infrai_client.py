"""Small typed REST client for the storage and cron calls used by the demo."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


@dataclass
class InfraiClient:
    base_url: str = "https://api.infrai.cc"
    api_key: str = ""

    def __post_init__(self) -> None:
        self.api_key = self.api_key or os.environ["INFRAI_API_KEY"]

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(4):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status == 429 and attempt < 3:
                    retry_after = exc.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                if status >= 500 and attempt < 3:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(f"HTTP {status}", status) from exc
            except URLError as exc:
                if attempt == 3:
                    raise InfraiError(str(exc.reason), 0) from exc
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error", "request rejected"), status)
            return envelope.get("data")
        raise InfraiError("request retry limit reached", 0)

    def create_bucket(self, name: str) -> Any:
        return self.call("POST", "/v1/storage/bucket/create", {"name": name})

    def set_lifecycle(self, bucket: str, days: int) -> Any:
        return self.call(
            "POST",
            f"/v1/storage/bucket/set_lifecycle/{bucket}",
            {"rules": [{"id": "throwaway-game-objects", "status": "Enabled", "prefix": "", "expiration": {"days": days}}]},
        )

    def list_objects(self, bucket: str) -> Any:
        return self.call("GET", f"/v1/storage/object/list/{bucket}")

    def head_object(self, bucket: str, key: str) -> Any:
        return self.call("GET", f"/v1/storage/object/head/{bucket}/{key}")

    def delete_object(self, bucket: str, key: str) -> Any:
        return self.call("DELETE", f"/v1/storage/object/delete/{bucket}/{key}")

    def create_sweep(self, task: str) -> Any:
        # The call site follows the readable idiom infrai.cron.create.
        return self.call("POST", "/v1/cron/create", {"cron_expr": "*/15 * * * *", "task": task})
