"""
Application configuration settings for Daily Agent.

Path: src/daily/config/settings.py
"""

import os
from pathlib import Path

from pydantic import Field, HttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Production settings for Daily AI Agent.

    Key Features:
        - Playwright-only login (robots.txt compliant)
        - Cookie persistence for session reuse
        - Dynamic publication ID discovery
        - Rate limiting per robots.txt (1s crawl-delay)
        - Multi-model Ollama support

    Example:
        >>> from src.daily.config.settings import settings
        >>> settings.max_iterations
        5
        >>> settings.rate_limit_min_delay
        1.0
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_ignore_empty=True
    )

    # ============================================================================
    # PUBLICATION SOURCE CONFIGURATION
    # ============================================================================

    publication_base_url: HttpUrl = Field(
        ...,
        description="Publication base URL"
    )

    # Publication paths (loaded dynamically from PUB_XX env vars)
    publication_paths: list[str] = Field(
        default_factory=list,
        description="List of publication paths (from PUB_01, PUB_02, etc.)"
    )

    # Credentials (for Playwright login)
    publication_email: str = Field(
        ...,
        description="Publication account email"
    )
    publication_password: str = Field(
        ...,
        min_length=6,
        description="Publication account password"
    )

    # ============================================================================
    # PLAYWRIGHT BROWSER CONFIGURAION
    # ============================================================================

    playwright_headless: bool = Field(
        default=True,
        description="Run browser in headless mode"
    )
    playwright_timeout: int = Field(
        default=30000,
        ge=5000,
        le=120000,
        description="Playwright timeout in milliseconds"
    )
    playwright_cookies_file: Path = Field(
        default=Path(".playwright_cookies.json"),
        description="Path to save/load session cookies"
    )

    # ============================================================================
    # RATE LIMITING (robots.txt compliance: Crawl-delay: 1)
    # ============================================================================

    rate_limit_min_delay: float = Field(
        default=1.0,
        ge=1.0,  # MUST be >= 1.0 per robots.txt
        le=10.0,
        description="Minimum delay between requests (robots.txt: 1s)"
    )
    rate_limit_max_delay: float = Field(
        default=3.0,
        ge=1.0,
        le=15.0,
        description="Maximum delay with jitter (seconds)"
    )


    # ========================================
    # ChromaDB Settings (NEW)
    # ========================================
    chromadb_path: Path = Field(
        default=Path("./data/chromadb"),
        description="ChromaDB storage directory"
    )

    chromadb_collection_name: str = Field(
        default="investment_articles",
        description="Collection name for articles"
    )

    chromadb_similarity_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Similarity threshold for deduplication (0.0-1.0)"
    )

    chromadb_embedding_model: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence transformer model name for embeddings"
    )

    # ============================================================================
    # HTTP CONFIGURATION
    # ============================================================================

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
    user_agent: str = Field(
        default="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        min_length=1,
        description="HTTP User-Agent string"
    )

    # ============================================================================
    # LOGGING CONFIGURATION
    # ============================================================================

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

    # ============================================================================
    # AGENT CONFIGURATION
    # ============================================================================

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

    # ============================================================================
    # OLLAMA LLM CONFIGURATION
    # ============================================================================

    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL"
    )
    ollama_default_model: str = Field(
        default="llama3.2:3b",
        description="Default Ollama model"
    )

    ollama_model_fast: str | None = Field(
        default="llama3.2:3b",
        description="Fast model for simple tasks"
    )
    ollama_model_advanced: str | None = Field(
        default="llama3.1:8b",
        description="Advanced model for categorization"
    )
    ollama_model_ultra: str | None = Field(
        default="qwen2.5:14b",
        description="Ultra model"
    )

    # ============================================================================
    # EMAIL NEWSLETTER SENDING
    # ============================================================================

    gmail_email: str = Field(
        ...,
        description="Gmail sender address for newsletters"
    )
    gmail_app_password: str = Field(
        ...,
        min_length=16,
        max_length=16,
        description="Gmail app password (16 chars, no spaces)"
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

    email_recipients_raw: str = Field(
        default="",
        description="Comma-separated email recipients (user1@gml.com,user2@gml.com)"
    )

    @property
    def email_recipients(self) -> list[str]:
        """
        Parse raw recipients string into validated list.

        Returns:
            List of trimmed email addresses
        """
        if not self.email_recipients_raw.strip():
            return []
        return [
            email.strip()
            for email in self.email_recipients_raw.split(',')
            if email.strip()
        ]

    def model_post_init(self, __context) -> None:
        """Load dynamic PUB_XX paths from environment."""
        from pydantic_settings.sources import DotEnvSettingsSource

        # Get all env vars from .env file
        dotenv_source = DotEnvSettingsSource(
            Settings,
            env_file=".env",
            env_file_encoding="utf-8",
            case_sensitive=False
        )

        # Collect PUB_XX variables
        pub_paths = []
        env_vars = dotenv_source()

        # Also check os.environ for runtime vars
        all_vars = {**os.environ, **env_vars}

        for key, value in all_vars.items():
            key_upper = key.upper()
            if key_upper.startswith("PUB_") and key_upper[4:].isdigit() and value:
                pub_paths.append((key_upper, value))

        # Sort by key (PUB_01, PUB_02, ...)
        pub_paths.sort(key=lambda x: x[0])

        if pub_paths:
            self.publication_paths = [path for _, path in pub_paths]

    # ============================================================================
    # VALIDATORS
    # ============================================================================

    @field_validator("gmail_app_password")
    @classmethod
    def validate_gmail_app_password(cls, v: str) -> str:
        """
        Auto-remove spaces from Gmail app password.

        Args:
            v: Raw password string

        Returns:
            Cleaned 16-character password

        Raises:
            ValueError: If not exactly 16 chars after cleaning
        """
        cleaned = v.replace(" ", "")
        if len(cleaned) != 16:
            raise ValueError(
                f"Gmail app password must be 16 chars (got {len(cleaned)}). "
                "Generate: https://myaccount.google.com/apppasswords"
            )
        return cleaned

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """
        Validate logging level.

        Args:
            v: Log level string

        Returns:
            Uppercase log level

        Raises:
            ValueError: If invalid level
        """
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid:
            raise ValueError(f"log_level must be in {valid}, got '{v}'")
        return upper

    @field_validator("rate_limit_max_delay")
    @classmethod
    def validate_rate_limit_delays(cls, v: float, info) -> float:
        """
        Ensure max_delay >= min_delay.

        Args:
            v: max_delay value
            info: Validation context

        Returns:
            Validated max_delay

        Raises:
            ValueError: If max < min
        """
        min_delay = info.data.get("rate_limit_min_delay", 1.0)
        if v < min_delay:
            raise ValueError(
                f"rate_limit_max_delay ({v}) must be >= "
                f"rate_limit_min_delay ({min_delay})"
            )
        return v

    @field_validator("rate_limit_min_delay")
    @classmethod
    def validate_crawl_delay_compliance(cls, v: float) -> float:
        """
        Ensure compliance with robots.txt crawl-delay: 1.

        Args:
            v: Minimum delay value

        Returns:
            Validated delay

        Raises:
            ValueError: If delay < 1.0 seconds
        """
        if v < 1.0:
            raise ValueError(
                "rate_limit_min_delay must be >= 1.0 per robots.txt crawl-delay"
            )
        return v

# Global singleton instance
settings = Settings()
