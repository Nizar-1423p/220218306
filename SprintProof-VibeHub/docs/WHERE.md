# Where to change what

## Decision tree

1. **UI pages / copy** → `frontend/src/pages/`
2. **HTTP routes, probes, static serving** → `backend/app/main.py`, `backend/app/routers/`
3. **Business logic (derived status)** → `backend/app/services.py`, `derive_result` in `routers/testing.py`
4. **Database schema** → `backend/app/models.py` + a new Alembic file in `backend/alembic/versions/`
5. **Dependencies** → `backend/requirements.txt` / `frontend/package.json` + lock file in the same change
6. **Container image** → root `Dockerfile` and `.dockerignore`
7. **Tests** → `backend/tests/`, `frontend/src/__tests__/`, `tests/e2e/smoke.py`
8. **Product / business rule text** → `PRODUCT.md` (then the code that enforces it)

## Path map

| Area | Path | Notes |
|------|------|--------|
| App entry | `backend/app/start.py` | migrate under a lock, optional demo seed, then uvicorn |
| HTTP / API routes | `backend/app/main.py`, `backend/app/routers/` | Probes before auth |
| Config / secrets | environment only | Key names in `docs/ARCHITECTURE.md` |
| Tests | `backend/tests/` | needs PostgreSQL, see `TEST_DATABASE_URL` |
| Project docs | `docs/project/` | architecture, user guide, test and security reports, course mapping |
| Platform samples | `.vibehub/samples/` | Reference only — not the deployable app |
