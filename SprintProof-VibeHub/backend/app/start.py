"""Container entrypoint: migrate (once, even with several replicas), optional demo seed, then serve.

Run:  python -m app.start
Settings come from environment variables only (see docs/ARCHITECTURE.md).
"""

import os
import sys

import uvicorn
from alembic.config import Config
from sqlalchemy import text

from alembic import command

from .config import DEFAULT_SECRET, settings
from .db import engine

MIGRATION_LOCK_ID = 413_000_001  # arbitrary constant shared by all replicas


def migrate() -> None:
    """Hold a Postgres advisory lock so only one replica migrates at a time."""
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    with engine.connect() as conn:
        conn.execute(text("SELECT pg_advisory_lock(:id)"), {"id": MIGRATION_LOCK_ID})
        try:
            command.upgrade(cfg, "head")
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": MIGRATION_LOCK_ID})
            conn.commit()


def main() -> None:
    if settings.secret_key == DEFAULT_SECRET:
        sys.exit("SECRET_KEY is not set. Set a long random value in the service environment.")
    migrate()
    if settings.seed_demo:
        from . import seed

        seed.run()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",  # noqa: S104  # nosec B104 - container must listen on all interfaces
        port=int(os.environ.get("PORT", "8000")),
        proxy_headers=True,  # real client IP behind the platform ingress (login throttle)
        forwarded_allow_ips="*",
    )


if __name__ == "__main__":
    main()
