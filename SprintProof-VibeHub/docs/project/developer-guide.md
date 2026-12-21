# Developer guide

Run locally: see README. Conventions:
- Backend: `ruff check .` must pass; every endpoint that writes needs a permission test in `tests/test_permissions.py`.
- Schema changes: `alembic revision --autogenerate -m "..."`, then review the file by hand and run upgrade, downgrade, upgrade.
- Frontend: `npm run typecheck && npm test && npm run build` before committing.
- Never put secrets in code or Dockerfiles; configuration comes from environment variables (`.env.example` lists them).
- Nothing is pushed to GitHub or deployed without the project owner's explicit approval.
