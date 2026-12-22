# Architecture

```
Browser ──> FastAPI container (static React build + /api/* on same origin, port 8000) ──> PostgreSQL 16
```

- **Frontend**: React + TypeScript + Vite, React Router. All server calls go through `src/api.ts`. Role-based hiding of buttons lives in `src/permissions.ts`; the server is the real authority.
- **Backend**: FastAPI, SQLAlchemy 2, Alembic. Routers per module in `app/routers/`; permission checks via `deps.require_roles` and project membership via `deps.get_project_for`.
- **Auth**: bcrypt password hashes, JWT in an HttpOnly, SameSite=strict cookie. Login attempts are throttled per IP and email.
- **Derived requirement status**: computed from the latest execution of each linked test case. No tests → Waiting for tests; any failed → Failed; all passed → Verified; otherwise Waiting for tests.

## Roles

| Capability | PM | BA | QA |
|---|---|---|---|
| Projects, members, users, sprints, tasks | write | read | read |
| Epics | write | write | read |
| Requirements | read | write | read |
| Test cases, test runs, execution, evidence | read | read | write |
| Move own assigned task | yes | yes | yes |
| See projects | all | member only | member only |

## ERD

```mermaid
erDiagram
  USER ||--o{ PROJECT_MEMBER : joins
  PROJECT ||--o{ PROJECT_MEMBER : has
  PROJECT ||--o{ EPIC : has
  PROJECT ||--o{ REQUIREMENT : has
  EPIC ||--o{ REQUIREMENT : groups
  PROJECT ||--o{ SPRINT : has
  SPRINT }o--o{ REQUIREMENT : plans
  SPRINT ||--o{ TASK : contains
  REQUIREMENT ||--o{ TASK : implemented_by
  REQUIREMENT }o--o{ TEST_CASE : covered_by
  TEST_CASE ||--o{ TEST_STEP : has
  PROJECT ||--o{ TEST_RUN : has
  TEST_RUN ||--o{ TEST_EXECUTION : has
  TEST_CASE ||--o{ TEST_EXECUTION : executed_as
  TEST_EXECUTION ||--o{ ATTACHMENT : attaches
  TEST_CASE ||--o{ EXECUTION_HISTORY : logs
  PROJECT ||--o{ ACTIVITY_LOG : records
```

## Reuse and independence

The reference project was only looked at to understand its feature set. No code, assets or credentials were copied; this codebase was written from scratch and shares no files with it. Third-party libraries are listed in `backend/requirements.txt` and `frontend/package.json`.
