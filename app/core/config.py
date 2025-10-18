"""Application configuration."""

from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    environment: str = Field(default="development", description="Environment name")
    log_level: str = Field(default="INFO", description="Logging level")
    api_title: str = Field(default="AWS Heimdall", description="API title")
    api_version: str = Field(default="1.0.0", description="API version")

    # Database
    database_url: str = Field(
        description="Database connection URL",
        default="postgresql+asyncpg://heimdall:heimdall_dev_password@localhost:5432/heimdall"
    )

    # Authentication
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    api_keys: str = Field(
        default="dev-key-1,dev-key-2",
        description="Comma-separated list of valid API keys"
    )

    # AWS Configuration
    aws_organizations_enabled: bool = Field(
        default=True,
        description="Enable AWS Organizations integration"
    )
    aws_assume_role_name: str = Field(
        default="HeimdallCrossAccountRole",
        description="IAM role name to assume in target accounts"
    )
    aws_session_duration: int = Field(
        default=3600,
        description="AWS session duration in seconds"
    )
    aws_default_region: str = Field(
        default="us-east-1",
        description="Default AWS region"
    )

    @property
    def valid_api_keys(self) -> List[str]:
        """Parse and return list of valid API keys."""
        return [key.strip() for key in self.api_keys.split(",") if key.strip()]

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment.lower() == "production"


# Global settings instance
settings = Settings()