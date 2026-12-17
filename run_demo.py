from datetime import datetime, timezone

from lifecycle_service import GameLifecycle
from infrai_client import InfraiClient


def main() -> None:
    service = GameLifecycle(InfraiClient())
    service.configure("https://example.com/internal/game-sweep")
    deleted = service.sweep(datetime.now(timezone.utc))
    print({"deleted": deleted, "bucket": service.bucket})


if __name__ == "__main__":
    main()
