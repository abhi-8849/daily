"""
Minimal smoke tests for settings configuration.

Path: tests/test_config/test_settings.py
"""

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

    def test_default_values_documented(self):
        """
        Document expected default values.

        Example:
            >>> settings = Settings()
            >>> settings.request_timeout
            30
        """
        test_settings = Settings()

        # Document defaults (acts as living documentation)
        assert test_settings.request_timeout == 30
        assert test_settings.max_retries == 3
        assert test_settings.user_agent == "Daily-NewsBot/1.0"
