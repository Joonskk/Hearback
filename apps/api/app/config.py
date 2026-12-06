from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://hearback:hearback@localhost:5432/hearback"
    environment: str = "local"
    jwt_secret: str = "local-dev-secret-not-for-production-use"
    jwt_audience: str = "hearback-api"
    aws_region: str = "us-east-2"
    s3_bucket: str = "hearback-resumes-local"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"


settings = Settings()
