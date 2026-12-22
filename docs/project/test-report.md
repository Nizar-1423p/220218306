# Test report (21 Dec 2026)

Everything below was run in the development environment (Python 3.13, Node 22, PostgreSQL 16, Chrome via Playwright).

| Layer | Command | Result |
|---|---|---|
| Backend unit/API/permission/security | `pytest --cov=app` | 47 passed, 89% line coverage |
| Lint | `ruff check .` | clean |
| Migrations | `alembic upgrade head`, `downgrade base`, `upgrade head` | all succeeded on PostgreSQL 16 |
| Frontend typecheck / build | `npm run typecheck`, `npm run build` | clean |
| Frontend unit | `npm test` | 14 passed (permissions, API client, login form) |
| End to end | `python tests/e2e/smoke.py` | 14 of 14 passed (PM, BA, QA flows in a real browser) |

## Not verified
- `docker compose build/up`: the Docker daemon was not reachable here. The compose file passes `docker compose config`, but the images have not been built or run.
- The GitHub Actions workflow has never run (nothing is pushed).
- No load, accessibility-audit or cross-browser testing; only Chrome was used.
- Backend coverage is lowest in `seed.py` (not exercised by pytest) and `routers/requirements.py` (75%).


## Update 21 Dec 2026 (term-project gaps closed)
Run locally after adding step results, requirements in sprints, epic priority and test case copy:
- Backend: `pytest --cov=app --cov-fail-under=80` → 52 passed, coverage 90.5%; `ruff check` and `ruff format --check` clean; migrations `0001`/`0002` upgrade and downgrade on PostgreSQL 16.
- Frontend: typecheck clean, Vitest 14 passed, production build succeeds.
- End to end (Chrome, real API and database): 16 of 16 passed, including copying a test case, failing a step, and seeing the sprint board show *Failed*.
- Not tested here: the Docker images (no Docker daemon in this environment; the build ran on your Windows PC earlier, before these changes), the GitHub Actions run, the Kubernetes manifests on a cluster.

## Update 21 Dec 2026 (evidence attachments, design B, Kubernetes check)
- Backend: `pytest --cov=app --cov-fail-under=80` -> 66 passed, coverage 88%; `ruff check` and `ruff format --check` clean; migrations `0001` to `0003` upgrade and downgrade on PostgreSQL 16. 14 new tests cover who may upload, size, content-based type check, filename cleaning, the 5-file limit and project isolation.
- Frontend: typecheck clean, Vitest 15 passed, build succeeds.
- End to end (Chrome, real API and database): 17 of 17 passed, including attaching and removing an evidence file.
- Kubernetes: `kubernetes-validate` passes all manifests for 1.30 and 1.32. This checks the schema only; nothing was applied to a cluster.
- Not tested here: Docker images, the GitHub Actions run, an AI feature (not built).

## Update 22 Dec 2026 (GitHub Actions CI and VibeHub deployment)
- GitHub Actions CI (`main`): all 4 jobs (`backend`, `frontend`, `security`, `docker`) passed (`15/15` Vitest tests, backend pytest + coverage gate, `bandit`, `detect-secrets`, `pip-audit`, `npm audit`, `kubernetes-validate`, and Docker Compose build).
- VibeHub pipeline: passed `secret-scan` (0), `sast` (0), `sca` (0), and `image-scan` (0 fixable findings) and deployed live at `https://ceng413-220218306.okan-uni.atptech.services`.
- Live smoke verification: `/healthz` returns `ok`, HTTPS login works, project creation persists across reloads in PostgreSQL, and project-level visibility isolation between PM and BA was verified.
