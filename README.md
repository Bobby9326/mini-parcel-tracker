# Mini Parcel & Status Tracker

A small web app to record parcels and move them through a strict status workflow.

| Layer | Choice |
|---|---|
| Frontend | React 18 + TypeScript (Vite), plain CSS, Inter + Noto Sans Thai |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 (sync), Alembic |
| Data | PostgreSQL 16 (storage) and Redis 7 (cache) |
| Tooling | Docker Compose, Git, pytest |

## Run it

Requires Docker with Compose v2+.

```bash
docker compose up --build
```

| What | URL |
|---|---|
| App (UI) | http://localhost:3000 |
| API + Swagger UI | http://localhost:8000/docs |
| Health check | http://localhost:8000/api/health |

The first start builds the images, waits for PostgreSQL and Redis to be healthy, applies the database migration, then starts the API and the UI. No `.env` file is needed; defaults are built in. To change them, copy `.env.example` to `.env`.

Optional demo data (18 parcels, Thai and English names, every status):

```bash
docker compose exec backend python -m scripts.seed
```

Reset everything including the database: `docker compose down -v`.

## Run the unit tests

```bash
cd backend
python -m venv .venv
# macOS/Linux: source .venv/bin/activate     Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

The tests need **no Docker, PostgreSQL or Redis**: they use in-memory SQLite and `fakeredis`. There are 53 test cases:

- `tests/modules/workflow/test_rules.py` – every status rule, as pure functions (no DB).
- `tests/modules/parcels/test_service.py` – business logic: defaults, generated tracking numbers, duplicates, cache fill / hit / invalidation, pagination and filter.
- `tests/api/test_parcels_api.py` – the HTTP API end to end, including "Redis is down, API still works".

## API

All endpoints are under `/api`. Errors always look like `{"detail": "...", "code": "..."}`.

| Method & path | Purpose | Notes |
|---|---|---|
| `POST /parcels` | Create | Status is always `PENDING`. `tracking_number` optional (generated as `PCL-YYYYMMDD-XXXXXX`). `201` |
| `GET /parcels?page=1&page_size=10&status=PACKED` | List | `page_size` 1–100. Returns `items, total, page, page_size, total_pages` |
| `GET /parcels/{id}` | Detail | Served through Redis cache |
| `PATCH /parcels/{id}/status` | Change status | Body `{"status": "PACKED"}` |
| `GET /health` | Health | Checks the database; reports Redis |

| HTTP | `code` | When |
|---|---|---|
| 404 | `PARCEL_NOT_FOUND` | Unknown id |
| 409 | `INVALID_TRANSITION` | Status change breaks the rules (message says what is allowed) |
| 409 | `DUPLICATE_TRACKING_NUMBER` | Tracking number already exists |
| 422 | `VALIDATION_ERROR` | Empty/invalid fields; includes per-field `errors` |

## Status rules

```
PENDING -> PACKED -> SHIPPED -> DELIVERED
PENDING / PACKED -> CANCELLED
```

No skipping, no going back. `DELIVERED` and `CANCELLED` are final. The whole rule set is one dictionary in `backend/app/modules/workflow/rules.py`. The API also returns `allowed_next_statuses` on every parcel, so the UI shows only valid actions and never duplicates the rules.

## Design decisions

**Modular monolith.** `backend/app/modules/` has three modules, `workflow` (status rules), `caching` (Redis) and `parcels` (API, service, repository, model), on top of a shared `core/` (config, database, redis, errors, pagination). Dependencies point one way: `parcels -> workflow / caching -> core`. Inside `parcels`: `router -> service -> repository -> model`. The router only handles HTTP, the service holds the business logic and owns the transaction, the repository holds SQL only.

**Concurrent status changes.** `PATCH` runs in one transaction that locks the row with `SELECT ... FOR UPDATE`, validates the transition against the *locked* current status, writes, and commits. Two simultaneous requests therefore can't both pass validation against the same old status.

**Cache (Redis).** Cache-aside for `GET /parcels/{id}` only. Key `parcel:{id}`, TTL 60 s. A successful status change deletes the key after commit. Redis errors are logged and treated as a cache miss, so the API keeps working if Redis is down. A cache miss for an unknown id is not cached.

**Tracking number uniqueness** is enforced by a database `UNIQUE` constraint (not just a pre-check), so it is safe under concurrent creates; the violation is mapped to `409`.

**Status storage.** A text column with a `CHECK` constraint rather than a native PostgreSQL `ENUM`, which is awkward to change later.

**Sync SQLAlchemy.** Simpler to read and test; throughput isn't a goal of this app.

**Docker.** Services start in order using healthchecks (`depends_on: condition: service_healthy`). Migrations run automatically when the backend starts. PostgreSQL and Redis ports are not published to the host. `.gitattributes` forces LF line endings so Windows checkouts don't break the Linux containers.

## Notes and trade-offs

- The UI is in English; parcel data (names, addresses) can be Thai.
- API tests run on SQLite, which ignores `SELECT ... FOR UPDATE`; the locking behaviour is by design and was checked against a real PostgreSQL 16, not covered by the automated tests.
- Ordering is newest first (`id DESC`). Page-number pagination is used; for very large tables keyset pagination would scale better.
- No authentication and no status history, which were outside the brief. A `parcel_status_logs` table written inside the same transaction as the status change would be the natural extension.
- Possible tiny race: a `GET` can re-cache the old value in the instant between a `PATCH` commit and its cache delete. The 60 s TTL bounds it. Deleting before and after commit, or versioned keys, would close it.

## Project structure

```
backend/
  app/
    main.py                  app wiring, CORS, health
    core/                    config, database, redis, exceptions, error handlers, pagination
    modules/
      workflow/              enums, rules (transition map), InvalidTransitionError
      caching/               parcel_cache (Redis cache-aside, fail-safe)
      parcels/               router, schemas, service, repository, models, exceptions
  alembic/versions/          0001_create_parcels.py
  scripts/seed.py            optional demo data
  tests/                     workflow, service, API
frontend/
  src/                       App, api client, useParcels hook, components, styles.css
  nginx.conf                 serves the build and proxies /api to the backend
docker-compose.yml
```
