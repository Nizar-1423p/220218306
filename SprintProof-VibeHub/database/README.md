# Database

PostgreSQL 16. The schema is owned by Alembic migrations in `backend/alembic/versions/`; there is no hand-maintained SQL.

```bash
cd backend
alembic upgrade head      # create / update schema
alembic downgrade base    # drop everything (dev only)
SEED_DEMO=true python -m app.seed   # demo users + sample project (refuses if users exist)
```

Key integrity rules enforced by the database, not only by the API:
- one active sprint per project (partial unique index `uq_one_active_sprint`)
- sprint and project end date must not precede start date (CHECK)
- a requirement-test link is unique per pair
- execution history is append-only (the API has no update/delete for it)
