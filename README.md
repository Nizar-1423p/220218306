# SprintProof

Web-based Software Project Management and Quality Assurance system: projects, requirements and epics, sprints and tasks, test cases and runs, role-based access (PM / BA / QA), and reports with requirement-to-test traceability.

**Roles**: Project Manager (projects, epics, sprints, which requirements go in a sprint), Business Analyst (epics, requirements, acceptance criteria), QA Analyst (test cases with ordered steps and copy, test runs with a result per step and evidence attachments).

**Live status**: a failed step fails its test, all steps passed passes it; all tests of a requirement passed means *Verified*, any failed means *Failed*, otherwise *Waiting for tests*. The sprint board shows that status live.

**Stack**: React + TypeScript + Vite, FastAPI, SQLAlchemy + Alembic, PostgreSQL 16, Docker Compose, GitHub Actions, VibeHub.

## Run with Docker (one image, local PostgreSQL)
```bash
cp .env.example .env     # then edit every placeholder value (on Windows CMD: copy .env.example .env)
docker compose up --build
# open http://localhost:8080
```

## VibeHub
This repository is laid out for VibeHub: root `Dockerfile`, one service on `PORT` (8000), `/healthz` and `/readyz`, database from `DATABASE_URL`. In the VibeHub service settings set `SECRET_KEY`, `COOKIE_SECURE=true` and (for a demo) `SEED_DEMO=true` with `SEED_PASSWORD`. Live deployment: `https://ceng413-220218306.okan-uni.atptech.services` (service `app-2220218306-web`, linked PostgreSQL component). Agent maps: `AGENTS.md`, `PRODUCT.md`, `docs/`.
Set `SEED_DEMO=true` in `.env` for sample users and data (local use only).

## Kubernetes (course exercise, not used by VibeHub)
VibeHub runs the container on its own cluster. `k8s/` holds the manifests written for the course (ConfigMap, Secret template, probes, requests and limits); `k8s/app.yaml` is one Deployment for the single image (probes use `/healthz` and `/readyz`, read-only root filesystem, no service-account token, seccomp). They pass `kubernetes-validate` but were never applied to a cluster.

## CI and security checks (`.github/workflows/ci.yml`)
Backend: ruff, pytest with an 80% coverage gate, pip-audit. Frontend: typecheck, tests, build, npm audit. Security job: bandit (SAST), detect-secrets (with verified false positives marked inline via `pragma: allowlist secret`), `scripts/check_dockerfiles.py` (pinned base image, non-root user), `kubernetes-validate`, and a CycloneDX SBOM uploaded as an artifact. The workflow uses `permissions: contents: read` and passes on GitHub Actions (`main`), alongside VibeHub's `secret-scan`, `sast`, `sca`, and `image-scan` build gates (see `docs/project/test-report.md`). Actions are pinned to major versions, not commit SHAs.

## AI use log
Tool: Claude (Anthropic) was used as a coding assistant alongside manual review, verification, and testing.

| Task | What the AI produced | A mistake it made | What I changed |
|---|---|---|---|
| Plan and design | Modules, ERD, role matrix, screens | Planned sprints around tasks only; the term-project brief wants requirements inside sprints (fixed later) | Checked the design against the `FR-01`–`FR-24` brief and required linking requirements directly to sprints with live derived status |
| Backend API | FastAPI routers, models, migrations, RBAC, tests | Saved results per test case, not per step (fixed in migration 0002) | Verified RBAC `403` enforcement, step-level result derivation, and PostgreSQL migration behavior |
| Demo login data | Users on `.test` addresses | The e-mail validator rejects `.test`, so every login returned 422 (switched to `example.com`) | Tested login locally, caught the `422` validation failure, and switched demo accounts to `example.com` |
| First migration | `0001` schema | The `exec_status` enum was created twice and failed on real PostgreSQL (patched) | Tested Alembic migrations on a clean PostgreSQL container and verified the fix |
| Frontend | React pages, API client, tests | Missing `.css` type declaration broke the type check; modal inputs lost focus after each key (fixed, with a test) | Tested modals and forms manually in the browser and verified `tsc --noEmit` and Vitest pass |
| End-to-end test | Playwright script | It marked the wrong test case as failed, so the check was wrong (fixed) | Verified the E2E scenario matches the live demo flow and checks sprint board status updates |
| Docker and CI | Dockerfiles, compose, workflow | An empty `SEED_PASSWORD` broke the demo seed, and the seed exited on a second start (fixed) | Built and ran the stack with Docker Compose, tested restarts, and ran the CI pipeline commands locally |
| Quality audit and fixes | Cleanup and security hardening fixes | Left stray `.whl` files in the repo, a bandit finding in `start.py`, a wrong delete permission for epics, and an attachment check that let markup through as text | Removed `.whl` files, updated `.gitignore`/`.dockerignore`, resolved `bandit` `B104`, fixed `delete_epic` permissions, tightened attachment validation, and synced `PRODUCT.md` and `k8s/app.yaml` |
| VibeHub deploy and CI gates | Deployment setup and security scan fixes | `.secrets.baseline` triggered VibeHub `secret-scan` (14 findings), dynamic SQL `TRUNCATE` in `conftest.py` failed VibeHub `sast`, and removing the baseline broke GitHub Actions `detect-secrets` | Removed `.secrets.baseline`, switched test cleanup in `conftest.py` to SQLAlchemy metadata `drop_all`/`create_all`, added inline `pragma: allowlist secret` allowlists, and verified green runs on both GitHub Actions and VibeHub |

More: `docs/project/course-mapping.md` (course requirement to where it is done), `docs/project/architecture.md`, `docs/project/user-guide.md`, `docs/project/developer-guide.md`, `docs/project/test-report.md`, `docs/project/security-report.md`.
