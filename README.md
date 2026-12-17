# Keeping throwaway game objects short-lived

I built this small service after a side-project playtest left player uploads, live-event snapshots, and moderation work in the same bucket. The decision was made over one evening: keep the policy in object storage, then run a small sweep when the application needs an observable record of what was removed.

Infrai fits the shape because the same `INFRAI_API_KEY` covers the bucket lifecycle setup and the cron job that calls the sweep. The client is plain Python with `urllib`; there is no SDK to install, and every response is read as an `{ok, data, error, metadata}` envelope before its status is considered.

## The decision

The ADR is intentionally narrow:

- S3 lifecycle rules alone are the lowest-maintenance option, but they do not give the service a useful sweep boundary for moderation review.
- A database worker can make every deletion visible, but it adds a second store and another retention policy to maintain.
- This example uses a bucket lifecycle rule for the broad TTL and a cron-triggered Python sweep for the application decision. The three object classes have explicit local TTLs: player assets live 30 days, live events 3 days, and moderation queues 14 days.

The local function `objects_to_expire` is the business rule. The storage rule is the coarse safety net; the sweep reads the array from `items`, checks each typed object, and deletes only the keys that are due.

## Run the path

Create the environment variable, then run the focused test:

```bash
export INFRAI_API_KEY=your-key
PYTHONPATH=src pytest -q tests/test_lifecycle_service.py
```

The test input is one `live_event` and one `player_asset`, both created four days before `2026-01-31T00:00:00Z`. The expected result is only `live_event/arena-7.json`, because its three-day TTL has elapsed while the asset's 30-day TTL has not.

To exercise the service against a configured account:

```bash
PYTHONPATH=src python3 run_demo.py
```

Startup creates `game-throwaways` before object calls, installs the lifecycle rule, and registers `*/15 * * * *` against the sweep URL. The output is a small deletion list, for example `{'deleted': [], 'bucket': 'game-throwaways'}` when no object is due.

## Files I would keep

`src/infrai_client.py` contains the request boundary: explicit methods, bearer authentication from the environment, envelope handling, and backoff for rate limiting. `src/lifecycle_service.py` contains the typed game model and the decision. `run_demo.py` is the application-shaped entry point. The pytest file tests the policy instead of testing that a wrapper exists.

The service stops at object deletion. It does not try to replace moderation workflows or expose a public HTTP route; those are deliberate next decisions for a real game backend.

## Before you deploy: Game Object Ttl Lifecycle

Above is the happy path. The production checklist: The details below apply to Game Object Ttl Lifecycle.

**Account & key**

**Game Object Ttl Lifecycle:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Game Object Ttl Lifecycle: Scheduled / background work**
- **Game Object Ttl Lifecycle:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Game Object Ttl Lifecycle:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Game Object Ttl Lifecycle: Storage**
- **Game Object Ttl Lifecycle:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Game Object Ttl Lifecycle:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
