# reading-backend

FastAPI service for an English reading-learning app. JWT-authenticated REST API with offline-first sync (`last-write-wins by version`).

## Features

- 9 REST endpoints across auth / articles / sync / stats
- JWT auth (access + refresh tokens)
- MySQL persistence via SQLAlchemy 2.0 async + aiomysql
- Last-write-wins conflict resolution by `version` column on every table
- Incremental sync: client sends `last_sync_at` per table, server returns only newer rows
- Mock data: 50 articles + 30 vocab + 8 favorites + 5 reading-progress on first boot
- OpenAPI / Swagger UI at `/docs` (debug mode)

## Tech Stack

| Layer | Library | Version |
|---|---|---|
| Web framework | fastapi | 0.115 |
| ASGI server | uvicorn[standard] | 0.32 |
| ORM | sqlalchemy[asyncio] | 2.0.36 |
| MySQL driver | aiomysql / pymysql | 0.2.0 / 1.1.1 |
| Data validation | pydantic / pydantic-settings | 2.9 / 2.6 |
| JWT | python-jose[cryptography] | 3.3.0 |
| Password hash | bcrypt (direct, not passlib) | 4.0.1 |
| Env config | python-dotenv | 1.0 |

## Project Structure

```
reading-backend/
├── app/
│   ├── main.py                # FastAPI instance + lifespan
│   ├── config.py              # pydantic-settings (.env)
│   ├── database.py            # async engine, Base, get_db_session
│   ├── dependencies.py        # DI factories (get_*_service, get_current_user)
│   ├── mock_data.py           # seed admin + 50 articles + 30 vocab + 8 favs
│   ├── models/                # SQLAlchemy ORM (5 tables)
│   ├── schemas/               # Pydantic request/response DTOs
│   ├── repositories/          # data access layer
│   ├── services/              # business logic
│   ├── api/                   # FastAPI routers
│   └── utils/jwt_utils.py     # JWT + password hash
├── static/                    # debug.html
├── tools/check_hash.py         # one-off fix script
├── tests/                      # (empty; to add)
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
└── README.md
```

## API

| Method | Path | Auth |
|---|---|---|
| POST | `/api/auth/register` | - |
| POST | `/api/auth/login` | - |
| POST | `/api/auth/refresh` | - |
| GET | `/api/articles?page=&page_size=&category=&difficulty=&search=` | JWT |
| GET | `/api/articles/{id}` | JWT |
| POST | `/api/articles/{id}/download` | JWT |
| POST | `/api/sync/push` | JWT |
| POST | `/api/sync/pull` | JWT |
| GET | `/api/stats` | JWT |

Full OpenAPI: `GET /docs` (Swagger UI), `GET /openapi.json` (raw spec).

### Sync payloads

`POST /api/sync/push`

```json
{
  "changes": [
    {
      "table": "reading_progress",
      "record_id": 1,
      "operation": "update",
      "payload": {
        "user_id": 1, "article_id": 5,
        "last_position": 1200,
        "completion_rate": 80.0,
        "is_completed": false,
        "version": 3
      },
      "version": 4,
      "updated_at": "2026-07-17T..."
    }
  ]
}
```

Returns `{ merged: [...], conflicts: [...] }` per `last-write-wins by version`.

`POST /api/sync/pull`

```json
{ "last_sync_times": { "articles": "2026-07-16T10:00:00Z", ... } }
```

Returns `{ articles, reading_progress, vocabulary, favorites, server_time }` with rows newer than each timestamp.

## Database Schema

5 tables, all with `version INT` for conflict resolution:

| Table | Purpose | FK cascade on user delete |
|---|---|---|
| `users` | username + bcrypt password_hash | - |
| `articles` | title, content, category, difficulty, word_count, version | - |
| `reading_progress` | last_position, completion_rate, total_read_time, is_completed | CASCADE |
| `vocabulary` | word, definition, context_sentence, article_id (SET NULL) | CASCADE |
| `favorites` | article_id | CASCADE |

## Quick Start

### Prerequisites
- Python 3.11+
- MySQL 8.0+ (local or remote)

### Install and run (local)

```bash
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env         # then edit DATABASE_URL, SECRET_KEY
python -m uvicorn app.main:app --host 0.0.0.0 --port 8089
```

Open `http://127.0.0.1:8089/docs` for Swagger UI.

### Default credentials (dev mock)

```
admin / admin123
```

### Mock data behavior

`ENABLE_MOCK_DATA=true` (default):
- `users`: `DELETE WHERE username='admin'` + `ALTER TABLE users AUTO_INCREMENT=1` + `INSERT admin` → `admin.id` is always `1`
- `articles`: incremental insert by title (no DELETE) — repeats of the same template keep the same `id`
- `vocabulary` / `favorites` / `reading_progress`: incremental insert (skipped if `(user_id, word)` / `(user_id, article_id)` already exists)

⚠️ Deleting `admin` cascades to `reading_progress` / `favorites` / `vocabulary` (CASCADE). After a backend restart in dev, client-side `vocabulary`/`favorites` records may point to deleted mock rows. Uninstall and reinstall the client app to re-sync from scratch.

## Testing

```bash
pytest        # (to be added)
```

## Deployment

### Docker

```bash
cp .env.docker .env
docker compose up -d --build
```

Services: `mysql:8.0` + `backend` (2 workers, healthcheck, restarts always). MySQL data persisted in named volume `mysql_data`.

```bash
docker compose logs -f backend
docker compose down         # keep data
docker compose down -v      # also delete data
```

To enable the optional Nginx HTTPS reverse proxy:

```bash
mkdir -p nginx/conf.d nginx/certs
# add nginx config + certs
docker compose --profile with-nginx up -d
```

### Production checklist

- [ ] `SECRET_KEY` in `.env` set to 32+ random chars
- [ ] `MYSQL_*_PASSWORD` set to strong values
- [ ] `DEBUG=false` (disables SQL echo + Swagger UI)
- [ ] `ENABLE_MOCK_DATA=false`
- [ ] HTTPS terminated upstream (Nginx / cloud LB)
- [ ] Cloud-managed MySQL with SSL
- [ ] Log aggregation (stdout → ELK / Loki)
- [ ] Health check wired to load balancer
