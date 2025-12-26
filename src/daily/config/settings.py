"""
Application configuration settings.

Path: src/daily/config/settings.py
"""
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Settings can be configured via .env file or environment variables.
    All settings have sensible defaults for development.

    Attributes:
        request_timeout: HTTP request timeout in seconds.
        max_retries: Maximum retry attempts for failed requests.
        user_agent: User agent string for HTTP requests.
        newspaper_url: Default newspaper URL to crawl.

    Example:
        >>> settings = Settings()
        >>> settings.request_timeout
        30
        >>> settings.user_agent
        'Daily-NewsBot/1.0'
    """

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        case_sensitive = False,
        extra = "ignore"
    )

    # Http Configuration
    request_timeout: int = Field(
        default = 30,
        ge = 1,
        le = 300,
        description = "Request timeout in seconds"
    )
    max_retries: int = Field(
        default = 3,
        ge = 0,
        le = 5,
        description = "Max retry attempts"
     )
    user_agent :str = Field(
        default = "Daily-NewsBot/1.0",
        min_length = 1,
        description = "HTTP User-Agent string"
    )

    # Source Configuration
    newspaper_url: str = Field(
        default="https://news.google.co.in",
        description="Default newspaper URL"
    )

    # Logging config
    log_level: str = Field(
        default = "INFO",
        description = "Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    log_file: Optional[str] = Field(
        default = None,
        description = "Optional log file path"
    )

# Global settings instance - import this everywhere
settings = Settings()
