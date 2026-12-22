from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "dev-only-change-me-dev-only-change-me"  # pragma: allowlist secret


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://sprintproof:change-me@localhost:5432/sprintproof"  # pragma: allowlist secret
    )
    secret_key: str = DEFAULT_SECRET
    access_token_minutes: int = 120
    cookie_secure: bool = False
    cors_origins: str = "http://localhost:5173"
    seed_demo: bool = False
    bcrypt_rounds: int = 12
    static_dir: str = "static"  # built frontend; served by the API when the folder exists

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, v: str) -> str:
        """The platform injects a plain postgres:// URL; SQLAlchemy needs the driver name."""
        for plain in ("postgres://", "postgresql://"):
            if v.startswith(plain):
                return "postgresql+psycopg://" + v[len(plain) :]
        return v


settings = Settings()
