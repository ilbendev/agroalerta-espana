"""Configuración leída de variables de entorno o del fichero .env de la raíz."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", extra="ignore"
    )

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    # Opcional: sin token la aplicación funciona, solo no descarga de SiAR.
    siar_token: str | None = None
    # Avisos por Telegram, opcionales. La API solo necesita el nombre del bot.
    telegram_bot_token: str | None = None
    telegram_bot_username: str | None = None
    # Firma las sesiones. Sin valor por defecto a propósito.
    jwt_secret: str = Field(min_length=32)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
