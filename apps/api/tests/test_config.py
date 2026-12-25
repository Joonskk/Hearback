import pytest
from pydantic import ValidationError

from app.config import Settings

NEON_URL = "postgresql+psycopg://u:p@ep-x.us-east-2.aws.neon.tech/hearback?sslmode=require"


def test_local_defaults_are_allowed() -> None:
    settings = Settings(environment="local")

    assert settings.environment == "local"


def production(**overrides) -> Settings:
    """Valid production settings, with some of them replaced."""
    values = {
        "environment": "production",
        "jwt_secret": "a-real-secret",
        "database_url": NEON_URL,
        "openai_api_key": "sk-test",
        "cohere_api_key": "co-test",
        **overrides,
    }
    return Settings(**values)


def test_production_accepts_real_settings() -> None:
    settings = production()

    assert settings.database_url == NEON_URL


def test_production_rejects_the_local_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(environment="production", database_url=NEON_URL)


def test_production_rejects_a_localhost_database() -> None:
    with pytest.raises(ValidationError, match="localhost"):
        Settings(
            environment="production",
            jwt_secret="a-real-secret",
            database_url="postgresql+psycopg://hearback:hearback@localhost:5432/hearback?sslmode=require",
        )


def test_production_requires_tls_to_the_database() -> None:
    with pytest.raises(ValidationError, match="sslmode"):
        Settings(
            environment="production",
            jwt_secret="a-real-secret",
            database_url=NEON_URL.removesuffix("?sslmode=require"),
        )


def test_production_requires_an_openai_key() -> None:
    # Passed as None explicitly, so a key in your local .env can't hide the error.
    with pytest.raises(ValidationError, match="OPENAI_API_KEY"):
        production(openai_api_key=None)


def test_production_requires_a_cohere_key() -> None:
    with pytest.raises(ValidationError, match="COHERE_API_KEY"):
        production(cohere_api_key=None)
