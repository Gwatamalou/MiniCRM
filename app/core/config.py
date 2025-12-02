from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    DATABASE_URL: PostgresDsn
    DATABASE_ECHO: bool = False

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    APP_NAME: str = "MiniCRM"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ALLOWED_HOSTS: list[str] = ["*"]

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    REDIS_URL: str = "redis://localhost:6379/0"

    CACHE_TTL_SECONDS: int = 300

    @property
    def database_url(self) -> str:
        return str(self.DATABASE_URL)


settings = Settings()
