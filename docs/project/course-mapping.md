# Course requirement to where it is done (CENG413)

Status words: **Done** = built and checked here; **Partly** = built, with a stated gap; **Not done** = not in this project.

## Term project (slides: TermProject.pptx)
| Requirement | Status | Where |
|---|---|---|
| Three roles (PM, BA, QA) | Done | `backend/app/deps.py`, `frontend/src/permissions.ts`, `tests/test_permissions.py` |
| Project: create, edit, archive | Done | `routers/projects.py` (archive sets status to archived) |
| Epics with priority | Done | `models.Epic.priority`, migration 0002, `tests/test_workflows.py::test_epic_has_priority` |
| Requirements: create, edit, filter, linked tests | Done | `routers/requirements.py`, Requirements page |
| Test cases: link to requirements, ordered steps, copy | Done | `routers/testing.py` (`/copy`), `test_copy_test_case` |
| Sprints: create, add/remove requirements, states | Done | `routers/sprints.py`, `sprint_requirements` table, `test_sprint_requirements_board_shows_live_status` |
| Execution: step results, derived test and requirement status | Done | `derive_result` in `routers/testing.py`, `services.requirement_status`, `test_any_failed_step_fails_the_test_and_all_passed_passes_it` |
| Sprint board with live status | Done | `GET /sprints/{id}/board`, Sprints page |
| Execution history | Done | append-only `execution_history`, History dialog |
| Optional: roles and 403 | Done | role checks on every write |
| Optional: evidence attachments | Done | PNG, JPEG, GIF, PDF or text, max 2 MB and 5 per result; QA uploads, everyone in the project downloads; stored in PostgreSQL (no disk state) |
| Optional: AI features | Not done | |
| Published on VibeHub | Not done | Needs your explicit authorization to deploy |

## Engineering rules
| Rule | Status | Where |
|---|---|---|
| Stateless app, data in a database | Done | PostgreSQL; app keeps no files or sessions |
| Non-root user, pinned base image | Done | both Dockerfiles; checked by `scripts/check_dockerfiles.py` |
| Keys and settings from environment variables | Done | `backend/app/config.py`, `.env.example` |
| Secret scan | Done (local run) | `.secrets.baseline`, CI `security` job |
| Health endpoint and resource limits | Done | `/healthz`, `/readyz`; limits in `docker-compose.yml` and `k8s/*.yaml` (one Deployment for the single image, probes on `/healthz` and `/readyz`) |
| Unit tests and a pipeline with a security check | Done (pipeline not yet run on GitHub) | `.github/workflows/ci.yml` |
| README with run steps and an AI use log | Done | `README.md` |

## Weeks 4 to 8
| Week | Topic | Status | Notes |
|---|---|---|---|
| 4 | Dockerfile: pinned base, dependencies before code, non-root, .dockerignore, env vars | Done | `backend/Dockerfile`, `frontend/Dockerfile` |
| 5 | Compose: second service, named volume, healthcheck, `depends_on: service_healthy`, `.env` ignored | Done | `docker-compose.yml`; the frontend now waits for a healthy backend |
| 6 and 7 | Kubernetes: Deployment, Service, ConfigMap, Secret, probes, requests and limits | Partly | Manifests pass `kubernetes-validate` for 1.30 and 1.32 and run in CI; never applied to a real cluster |
| 8 | CI/CD and DevSecOps: lint, tests, coverage gate, SAST, dependency scan, secret scan, container rules, SBOM, least permissions | Done (local run) | CI file written; each command was run locally; GitHub has not run it; actions pinned to major versions only |
| HW-3 | Pipeline with lint, tests, a security check, README, screenshot of a green run | Partly | Everything except the screenshot of a green GitHub run |
