"""
Tests for model selection logic.

Path: tests/test_llm/test_model_selector.py
"""

import pytest
from unittest.mock import patch

from daily.llm.model_selector import ModelSelector, select_model


class TestModelSelectorInitialization:
    """Test ModelSelector initialization."""

    def test_default_initialization(self):
        """Test selector initializes with settings."""
        selector = ModelSelector()

        assert selector.default_model is not None
        assert selector.fast_model is not None
        assert selector.advanced_model is not None
        assert selector.ultra_model is not None

    @patch("daily.llm.model_selector.settings")
    def test_initialization_with_custom_models(self, mock_settings):
        """Test initialization with custom model config."""
        mock_settings.ollama_default_model = "custom:default"
        mock_settings.ollama_model_fast = "custom:fast"
        mock_settings.ollama_model_advanced = "custom:advanced"
        mock_settings.ollama_model_ultra = "custom:ultra"

        selector = ModelSelector()

        assert selector.default_model == "custom:default"
        assert selector.fast_model == "custom:fast"
        assert selector.advanced_model == "custom:advanced"
        assert selector.ultra_model == "custom:ultra"

    @patch("daily.llm.model_selector.settings")
    def test_fallback_to_default_when_specialized_missing(self, mock_settings):
        """Test fallback to default if specialized models not configured."""
        mock_settings.ollama_default_model = "llama3.2:3b"
        mock_settings.ollama_model_fast = None
        mock_settings.ollama_model_advanced = None
        mock_settings.ollama_model_ultra = None

        selector = ModelSelector()

        # All should fall back to default
        assert selector.fast_model == "llama3.2:3b"
        assert selector.advanced_model == "llama3.2:3b"
        assert selector.ultra_model == "llama3.2:3b"


class TestModelSelection:
    """Test model selection for different tasks."""

    def test_categorize_task_uses_advanced_model(self):
        """Test categorization uses fast model."""
        selector = ModelSelector()
        model = selector.select_model("categorize")

        assert model == selector.advanced_model

    def test_summarize_task_uses_ultra_model(self):
        """Test summarization uses ultra model."""
        selector = ModelSelector()
        model = selector.select_model("summarize")

        assert model == selector.ultra_model

    def test_reason_task_uses_advanced_model(self):
        """Test reasoning uses advanced model."""
        selector = ModelSelector()
        model = selector.select_model("reason")

        assert model == selector.advanced_model

    def test_ultra_task_uses_ultra_model(self):
        """Test ultra generation uses ultra model."""
        selector = ModelSelector()
        model = selector.select_model("ultra")

        assert model == selector.ultra_model

    def test_unknown_task_returns_default(self):
        """Test unknown task falls back to default model."""
        selector = ModelSelector()
        model = selector.select_model("unknown_task_xyz")

        assert model == selector.default_model

    def test_task_type_case_insensitive(self):
        """Test task type matching is case-insensitive."""
        selector = ModelSelector()

        model_lower = selector.select_model("categorize")
        model_upper = selector.select_model("CATEGORIZE")
        model_mixed = selector.select_model("CaTeGoRiZe")

        assert model_lower == model_upper == model_mixed

    def test_task_type_whitespace_stripped(self):
        """Test task type whitespace is stripped."""
        selector = ModelSelector()

        model_no_space = selector.select_model("categorize")
        model_with_space = selector.select_model("  categorize  ")

        assert model_no_space == model_with_space


class TestGetAvailableModels:
    """Test retrieval of available models."""

    def test_get_available_models_returns_all(self):
        """Test get_available_models returns complete dict."""
        selector = ModelSelector()
        models = selector.get_available_models()

        assert "default" in models
        assert "fast" in models
        assert "advanced" in models
        assert "ultra" in models

    def test_get_available_models_values_are_strings(self):
        """Test all model values are strings."""
        selector = ModelSelector()
        models = selector.get_available_models()

        for strategy, model in models.items():
            assert isinstance(model, str)
            assert len(model) > 0


class TestConvenienceFunction:
    """Test convenience function."""

    def test_select_model_function_works(self):
        """Test standalone select_model function."""
        model = select_model("categorize")

        assert isinstance(model, str)
        assert len(model) > 0

    def test_select_model_function_delegates_to_selector(self):
        """Test function creates selector internally."""
        model1 = select_model("summarize")
        model2 = select_model("summarize")

        # Should return same model for same task
        assert model1 == model2
