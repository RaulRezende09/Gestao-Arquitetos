"""Configurações da aplicação, carregadas de variáveis de ambiente (.env)."""
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://gestao_user:gestao_pass@localhost:5432/gestao_arquitetos"

    secret_key: str = "troque-esta-chave-por-uma-string-aleatoria-longa-e-secreta"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cors_origins: str = "null,http://localhost:5500,http://127.0.0.1:5500,http://localhost:8080"

    environment: str = "development"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def _normalizar_driver_postgres(cls, v: str) -> str:
        """Plataformas como Render/Heroku fornecem a URL como 'postgres://' ou
        'postgresql://' (sem driver). O SQLAlchemy exige o driver explícito."""
        if v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql+psycopg2://", 1)
        if v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+psycopg2://", 1)
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
