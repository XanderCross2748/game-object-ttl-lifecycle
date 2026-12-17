from datetime import datetime, timedelta, timezone

from lifecycle_service import GameObject, objects_to_expire


def test_live_event_expires_before_player_asset() -> None:
    now = datetime(2026, 1, 31, tzinfo=timezone.utc)
    event = GameObject("live_event/arena-7.json", "live_event", now - timedelta(days=4))
    asset = GameObject("player_asset/skin-7.json", "player_asset", now - timedelta(days=4))

    expired = objects_to_expire([event, asset], now)

    assert [item.key for item in expired] == ["live_event/arena-7.json"]
