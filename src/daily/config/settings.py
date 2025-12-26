"""
Application configuration settings for Daily Agent.

Path: src/daily/config/settings.py
"""
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Production settings for Daily AI Agent.


    Key Features:
        - Multi-model Ollama support
        - Email SMTP with app password validation
        - Publication service credentials
        - Agent iteration limits
        - Logging configuration

    Example:
        >>> from src.daily.config.settings import settings
        >>> settings.ollama_model
        'llama3.2:3b'
        >>> settings.max_iterations
        5
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # HTTP Configuration
    request_timeout: int = Field(
        default=30,
        ge=1,
        le=300,
        description="HTTP request timeout in seconds"
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum retry attempts"
    )
    user_agent :str = Field(
        default = "Daily-NewsBot/1.0",
        min_length = 1,
        description = "HTTP User-Agent string"
    )

    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )
    enable_logging: bool = Field(
        default=True,
        description="Enable structured logging"
    )
    log_file: str | None = Field(
        default=None,
        description="Optional log file path"
    )

    # Agent Configuration
    max_iterations: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum ReAct agent iterations"
    )
    max_articles: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum articles to process per run"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode (Rich UI)"
    )

    # Ollama LLM Configuration
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL"
    )
    ollama_default_model: str = Field(
        default="llama3.2:3b",
        description="Default Ollama model"
    )

    # Optional Ollama Models
    ollama_model_fast: str | None = Field(
        default="llama3.2:1b",
        description="Fast model for testing"
    )
    ollama_model_advanced: str | None = Field(
        default="llama3.1:8b",
        description="Advanced model for categorization"
    )
    ollama_model_coding: str | None = Field(
        default="qwen2.5:14b",
        description="Coding model"
    )

    # Publication Service Credentials
    publication_email: str = Field(
        ...,
        description="Publication service login email"
    )
    publication_password: str = Field(
        ...,
        description="Publication service login password"
    )

    # Email Newsletter Sending
    gmail_email: str = Field(
        ...,
        description="Email sender address for newsletters"
    )
    gmail_app_password: str = Field(
        ...,
        min_length=16,
        max_length=16,
        description="Email app password (16 chars, no spaces)"
    )

    # SMTP Configuration
    smtp_server: str = Field(
        default="smtp.gmail.com",
        description="SMTP server host"
    )
    smtp_port: int = Field(
        default=587,
        ge=1,
        le=65535,
        description="SMTP port (587 = TLS)"
    )

    # News categories
    article_categories: list[str] = Field(
        default=["Finance", "Politics", "Sports", "Technology", "World"]
    )

    # Validators
    @field_validator("gmail_app_password")
    @classmethod
    def validate_gmail_app_password(cls, v: str) -> str:
        """Auto-remove spaces from email app password."""
        cleaned = v.replace(" ", "")
        if len(cleaned) != 16:
            raise ValueError(
                f"Email app password must be 16 chars (got {len(cleaned)}). "
                "Generate: https://myaccount.google.com/apppasswords"
            )
        return cleaned

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate logging level."""
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid:
            raise ValueError(f"log_level must be {valid}, got '{v}'")
        return upper


# Global instance - import everywhere
settings = Settings()
