"""
Minimal smoke tests for settings configuration.

Path: tests/test_config/test_settings.py
"""

import pytest
from pathlib import Path
from unittest.mock import patch
from daily.config.settings import Settings, settings


class TestSettings:
    """Minimal tests for settings."""

    def test_settings_instance_loads(self):
        """
        Verify settings can be instantiated without errors.

        Example:
            >>> settings = Settings()
            >>> assert settings is not None
        """
        test_settings = Settings()
        assert test_settings is not None

    def test_global_settings_available(self):
        """
        Verify global settings instance is accessible.

        Example:
            >>> from daily.config.settings import settings
            >>> settings.request_timeout
            30
        """
        assert settings is not None
        assert hasattr(settings, "request_timeout")
        assert hasattr(settings, "max_retries")
        assert hasattr(settings, "user_agent")

    def test_playwright_paths_default(self):
        """Test Playwright paths use correct defaults."""
        test_settings = Settings()
        assert test_settings.playwright_cookies_file == Path(".playwright_cookies.json")

    def test_rate_limit_validator(self):
        """Test rate limit validation works."""
        test_settings = Settings(rate_limit_min_delay=1.5, rate_limit_max_delay=2.5)
        assert test_settings.rate_limit_min_delay == 1.5
        assert test_settings.rate_limit_max_delay == 2.5

    def test_log_level_validation(self):
        """Test log_level validator."""
        test_settings = Settings(log_level="DEBUG")
        assert test_settings.log_level == "DEBUG"

    def test_ollama_defaults(self):
        """Test Ollama model defaults."""
        test_settings = Settings()
        assert test_settings.ollama_base_url == "http://localhost:11434"
        assert test_settings.ollama_default_model == "llama3.2:3b"

    def test_smtp_defaults(self):
        """Test SMTP defaults."""
        test_settings = Settings()
        assert test_settings.smtp_server == "smtp.gmail.com"
        assert test_settings.smtp_port == 587

    def test_article_categories_default(self):
        """Test article categories default."""
        test_settings = Settings()
        assert test_settings.article_categories == ["Finance", "Politics", "Sports", "Technology", "World"]

    @patch.dict('os.environ', {'PUB_01': '', 'PUB_02': ''}, clear=True)
    def test_pub_paths_empty_when_no_env(self):
        """Test pub paths empty when no PUB_XX env vars set."""
        test_settings = Settings()
        assert test_settings.pub_01 == ""
        assert test_settings.pub_02 == ""
