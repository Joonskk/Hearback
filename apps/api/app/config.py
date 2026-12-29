from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_JWT_SECRET = "local-dev-secret-not-for-production-use"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://hearback:hearback@localhost:5432/hearback"
    environment: str = "local"
    jwt_secret: str = LOCAL_JWT_SECRET
    jwt_audience: str = "hearback-api"
    aws_region: str = "us-east-2"
    s3_bucket: str = "hearback-resumes-local"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"
    openai_api_key: str | None = None
    embedding_model: str = "text-embedding-3-small"
    cohere_api_key: str | None = None
    rerank_model: str = "rerank-v5.0-pro"
    answer_model: str = "claude-opus-5-5"
    ask_daily_limit: int = 30
    agent_model: str = "claude-haiku-5-5"
    agent_daily_limit: int = 20

    @model_validator(mode="after")
    def check_production_settings(self) -> "Settings":
        if self.environment != "production":
            return self
        if self.jwt_secret == LOCAL_JWT_SECRET:
            raise ValueError("JWT_SECRET must be set in production")
        if "localhost" in self.database_url:
            raise ValueError("DATABASE_URL points at localhost in production")
        if "sslmode=require" not in self.database_url:
            raise ValueError("DATABASE_URL must use sslmode=require in production")
        if self.openai_api_key is None:
            raise ValueError("OPENAI_API_KEY must be set in production")
        if self.cohere_api_key is None:
            raise ValueError("COHERE_API_KEY must be set in production")
        return self


settings = Settings()
