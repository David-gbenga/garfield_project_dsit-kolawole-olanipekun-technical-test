"""Configuration settings for Garfield."""

from enum import StrEnum

from pydantic_settings import BaseSettings


class Environment(StrEnum):
    """Environment types."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application settings.

    Loaded from environment variables with GARFIELD_ prefix.
    """

    # Environment
    environment: Environment = Environment.DEVELOPMENT

    # API settings
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # AWS settings
    aws_region: str = "eu-west-2"
    athena_database: str = "cats_raw"
    athena_output_location: str = "s3://cats-dev-raw-alpha/athena-results/"

    # Logging
    log_level: str = "INFO"

    # LangSmith (optional)
    langsmith_api_key: str | None = None
    langsmith_project: str = "garfield-dev"

    class Config:
        env_prefix = "GARFIELD_"
        case_sensitive = False


# Global settings instance
settings = Settings()
