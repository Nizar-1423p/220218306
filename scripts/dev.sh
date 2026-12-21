#!/usr/bin/env bash
# Local development without Docker. Needs PostgreSQL 16 running and DATABASE_URL set.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd backend && pip install -r requirements.txt -r requirements-dev.txt && alembic upgrade head)
(cd frontend && npm ci)
echo "Start the API:      cd backend && SEED_DEMO=true python -m app.seed; uvicorn app.main:app --reload"
echo "Start the frontend: cd frontend && npm run dev   (http://localhost:5173)"
