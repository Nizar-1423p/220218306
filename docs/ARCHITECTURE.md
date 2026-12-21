# Architecture

## Purpose

One container serves the React app and the FastAPI API on the same origin. Data lives in PostgreSQL (`DATABASE_URL`, injected by the platform when a Postgres component is linked). The app keeps no local files.

## Stack snapshot (code is the source of truth)

- Language / framework: Python 3.13, FastAPI, SQLAlchemy, Alembic; React + TypeScript (Vite) built into `/app/static`
- Entry: `python -m app.start`
- Listen port: `PORT` (default 8000) · probes `GET /healthz`, `GET /readyz` (readiness checks the database)

## VibeHub snapshot

Not verified yet. Fill from `GET /api/v1/agent/context` after the service exists in VibeHub (slug, port, linked components). Do not guess these values.

## Env keys (names only — never values)

| Key | Purpose |
|-----|---------|
| `DATABASE_URL` | PostgreSQL (platform injected; `postgres://` is converted to the psycopg driver) |
| `SECRET_KEY` | signs login tokens; required, the app refuses to start without it |
| `COOKIE_SECURE` | `true` when served over HTTPS |
| `SEED_DEMO`, `SEED_PASSWORD` | optional demo users and data; set `SEED_DEMO=false` for real use |
| `PORT` | listen port |

## Trust boundaries

Browser → app (HttpOnly SameSite=strict cookie, roles checked on every write in `backend/app/deps.py`) → PostgreSQL. Probes are public and registered before any auth.

## Deploy model

Build and deploy are VibeHub platform operations. Builds clone `main` from the git remote — commit and push first, with the vibe-coder's OK. Several replicas are safe: migrations run under a Postgres advisory lock.
