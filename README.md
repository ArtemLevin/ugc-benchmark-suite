# UGC Benchmark Suite & Service (FastAPI + MongoDB + Redis)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104%2B-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?logo=mongodb&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?logo=docker&logoColor=white)
![Ruff](https://img.shields.io/badge/Lint-Ruff-46A2F1?logo=ruff&logoColor=white)
![Black](https://img.shields.io/badge/Code%20style-Black-000000?logo=python&logoColor=white)
[![CI](https://img.shields.io/github/actions/workflow/status/USER/REPO/python.yml?label=CI&logo=github)](https://github.com/USER/REPO/actions/workflows/python.yml)

> Production‑ready UGC microservice (likes, reviews, bookmarks) with a hands‑on benchmarking lab for MongoDB + Redis caching patterns. Built with FastAPI, Beanie, and Redis. Includes Dockerized infra, observability (Jaeger/OTel, Sentry), and a clean test suite.

---

## Table of Contents

- [Overview](#overview)
- [Repository Layout](#repository-layout)
- [Quick Start](#quick-start)
  - [Run the UGC API](#run-the-ugc-api)
  - [Run the MongoDB+Redis Benchmarks](#run-the-mongodbredis-benchmarks)
- [Configuration](#configuration)
- [API Overview](#api-overview)
  - [Bookmarks](#bookmarks)
  - [Reviews](#reviews)
  - [Likes](#likes)
- [Benchmarks (MongoDB + Redis)](#benchmarks-mongodb--redis)
- [Development](#development)
- [Observability & Ops](#observability--ops)
- [CI](#ci)
- [License](#license)

---

## Overview

This repo contains two related pieces:

1. **UGC Service** — a FastAPI microservice implementing **bookmarks**, **likes**, and **reviews** on top of **MongoDB (Beanie ODM)** and **Redis**.
2. **Benchmark Lab** — reproducible scripts to profile **MongoDB + Redis** access patterns for UGC‑style entities (users, movies, likes, bookmarks, reviews).

Both parts are containerized and come with tests, linters, and type checks.

---

## Repository Layout

```
artemlevin-ugc_sprint_2/
├─ ugc-service/                 # FastAPI app (UGC API)
│  ├─ app/
│  │  ├─ api/v1/                # Routers: bookmarks, likes, reviews
│  │  ├─ models/                # Beanie documents
│  │  ├─ repositories/          # Persistence layer
│  │  ├─ services/              # Business logic (service layer)
│  │  ├─ middleware/            # Request logging middleware
│  │  └─ main.py                # App factory, /health, router mounting
│  ├─ tests/                    # Unit, integration & performance tests
│  ├─ docker-compose.yml        # API + MongoDB + Redis + Jaeger + Sentry (local)
│  └─ Dockerfile                # API runtime image
├─ src/
│  ├─ ugc_benchmark_core/       # Benchmark entities/cases/interfaces
│  └─ implementations/
│     └─ mongo_redis/           # MongoDB+Redis benchmark (scripts, compose)
│        ├─ main.py             # Entry point to run the suite
│        └─ docker-compose.yml  # MongoDB + Redis for the benchmark
└─ .github/workflows/python.yml  # CI (lint, type‑check, tests)
```

> Tip: There is an additional packaged variant under `src/implementations/ugc_benchmark_mongo_redis/` if you prefer an isolated pyproject; both variants target the same workload.

---

## Quick Start

### Run the UGC API

1) **Prepare env & infra**

```bash
cd ugc-service
cp .env.test .env
docker compose up -d  # brings up MongoDB, Redis, Jaeger, Sentry, etc.
```

2) **Start the API**

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
# or build & run the Docker image (port 8000 is exposed in Dockerfile)
```

3) **Smoke test**

```bash
curl http://localhost:8000/health
```

### Run the MongoDB+Redis Benchmarks

**Option A — scripts variant**

```bash
cd src/implementations/mongo_redis
docker compose up -d
python main.py
```

**Option B — packaged variant**

```bash
cd src/implementations/ugc_benchmark_mongo_redis
docker compose up -d
uv run python main.py   # or: python main.py
```

---

## Configuration

Create `.env` in `ugc-service/` (see `.env.test` for a complete example). Common keys:

| Variable | Purpose | Example |
|---|---|---|
| `MONGODB_URL` | Mongo connection string | `mongodb://root:example@mongodb:27017/ugc_service?authSource=admin` |
| `MONGODB_DATABASE` | DB name | `ugc_service` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/1` |
| `JAEGER_HOST` | Jaeger agent host | `jaeger` |
| `SENTRY_DSN` | Sentry DSN (optional) | *(empty by default)* |
| `ENVIRONMENT` | `development`/`production` | `production` |
| `LOG_FILE_PATH`, `LOG_LEVEL` | App logging | `/app/logs/app.log`, `INFO` |

---

## API Overview

All routes are mounted under **`/api/v1`**.

### Bookmarks

- **Create (idempotent)** — `POST /api/v1/bookmarks/`  
  Request:
  ```json
  { "user_id": "UUID", "film_id": "UUID" }
  ```
  Response: `201 Created` with body
  ```json
  {
    "id": "UUID",
    "user_id": "UUID",
    "film_id": "UUID",
    "created_at": "ISO8601"
  }
  ```

- **List user bookmarks** — `GET /api/v1/bookmarks/user/{user_id}?skip=0&limit=100`

- **Delete** — `DELETE /api/v1/bookmarks/{bookmark_id}`

### Reviews

- **Create** — `POST /api/v1/reviews/`  
  Request:
  ```json
  {
    "user_id": "UUID",
    "film_id": "UUID",
    "title": "string (≤200)",
    "content": "string (≤5000)",
    "rating": 0
  }
  ```

- **Get by id** — `GET /api/v1/reviews/{review_id}`
- **Update** — `PATCH /api/v1/reviews/{review_id}`
- **Delete** — `DELETE /api/v1/reviews/{review_id}`
- **List by film** — `GET /api/v1/reviews/film/{film_id}?skip=0&limit=100`
- **List by user** — `GET /api/v1/reviews/user/{user_id}?skip=0&limit=100`

### Likes

- **Create** — `POST /api/v1/likes/`  
  Request:
  ```json
  { "user_id": "UUID", "film_id": "UUID", "rating": 0 }
  ```

- **Get/Update/Delete** — `GET|PATCH|DELETE /api/v1/likes/{like_id}`
- **List by film** — `GET /api/v1/likes/film/{film_id}?skip=0&limit=100`
- **Average rating for a film** — `GET /api/v1/likes/film/{film_id}/average-rating`

> Schemas are defined under `ugc-service/app/schemas/*` and use Pydantic v2.

---

## Benchmarks (MongoDB + Redis)

This suite exercises **static reads** (with warm cache) and **real‑time operations** such as inserts/updates/invalidations. Example results captured for static reads on a sample dataset (10 iterations, warm cache):

- **User likes (cached)** — average ~**0.70 ms**  
- **User bookmarks (cached)** — average ~**0.30 ms**  
- **Movie stats (cached)** — average ~**0.23 ms**

Real‑time examples (10 iterations):

- **Add like to a film** — average ~**22.09 ms**  
- **Add bookmark** — average ~**0.48 ms**  
- **Add like to a review** — average ~**202.70 ms**

> Your numbers will vary by hardware and dataset size. See `src/implementations/mongo_redis/main.py` for the exact workload and config knobs.

---

## Development

- **Python**: 3.11 (Docker images use `python:3.11-slim`)
- **Install dev tools**:
  ```bash
  pip install -e .[dev,test]   # from repo root
  pre-commit install
  ```
- **Type checks**: `mypy .`
- **Linters/formatters**: `ruff check . --fix`, `black .`, `isort .`
- **Tests** (API):
  ```bash
  cd ugc-service
  docker compose up -d   # spin up mongodb/redis for tests
  pytest -v              # runs unit/integration/performance tests
  ```

---

## Observability & Ops

- **Logging** — structured request logs with latency and status code.
- **Tracing** — OpenTelemetry hooks and **Jaeger** integration (local compose).
- **Error tracking** — optional **Sentry** (configure `SENTRY_DSN`).
- **ELK** — Filebeat → Logstash pipeline examples under `ugc-service/elk/` for shipping container logs.

---

## CI

A GitHub Actions workflow (`.github/workflows/python.yml`) installs deps, runs **Black / isort / Ruff / MyPy**, and executes **pytest**.  
Update the CI badge at the top by replacing `USER/REPO` with your GitHub namespace.

---

## License

No license file is provided yet. If you intend to open‑source this repository, consider adding a permissive license (e.g., MIT or Apache‑2.0).
