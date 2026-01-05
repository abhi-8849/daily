"""
Tests for model selection logic.

Path: tests/test_llm/test_model_selector.py
"""

import pytest
from unittest.mock import patch, MagicMock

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

    @patch("daily.llm.model_selector.settings")
    def test_initialization_partial_models_configured(self, mock_settings):
        """Test initialization with partial model configuration."""
        mock_settings.ollama_default_model = "llama3.2:3b"
        mock_settings.ollama_model_fast = "llama3.2:1b"
        mock_settings.ollama_model_advanced = None  # Falls back
        mock_settings.ollama_model_ultra = "qwen2.5:14b"

        selector = ModelSelector()

        assert selector.fast_model == "llama3.2:1b"
        assert selector.advanced_model == "llama3.2:3b"  # Fallback to default
        assert selector.ultra_model == "qwen2.5:14b"


class TestModelSelection:
    """Test model selection for different tasks."""

    def test_categorize_task_uses_advanced_model(self):
        """Test categorization uses advanced model."""
        selector = ModelSelector()
        model = selector.select_model("categorize")

        assert model == selector.advanced_model

    def test_summarize_task_uses_advanced_model(self):
        """Test summarization uses advanced model."""
        selector = ModelSelector()
        model = selector.select_model("summarize")

        assert model == selector.advanced_model

    def test_reason_task_uses_advanced_model(self):
        """Test reasoning uses advanced model."""
        selector = ModelSelector()
        model = selector.select_model("reason")

        assert model == selector.advanced_model

    def test_complex_task_uses_ultra_model(self):
        """Test complex tasks use ultra model."""
        selector = ModelSelector()
        model = selector.select_model("complex")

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

    def test_empty_task_type_returns_default(self):
        """Test empty task type returns default model."""
        selector = ModelSelector()
        model = selector.select_model("")

        assert model == selector.default_model

    def test_whitespace_only_task_returns_default(self):
        """Test whitespace-only task returns default model."""
        selector = ModelSelector()
        model = selector.select_model("   ")

        assert model == selector.default_model


class TestGetModelForStrategy:
    """Test internal strategy-to-model mapping."""

    def test_fast_strategy_returns_fast_model(self):
        """Test fast strategy returns fast model."""
        selector = ModelSelector()
        model = selector._get_model_for_strategy("fast")

        assert model == selector.fast_model

    def test_advanced_strategy_returns_advanced_model(self):
        """Test advanced strategy returns advanced model."""
        selector = ModelSelector()
        model = selector._get_model_for_strategy("advanced")

        assert model == selector.advanced_model

    def test_ultra_strategy_returns_ultra_model(self):
        """Test ultra strategy returns ultra model."""
        selector = ModelSelector()
        model = selector._get_model_for_strategy("ultra")

        assert model == selector.ultra_model

    def test_unknown_strategy_returns_default(self):
        """Test unknown strategy returns default model."""
        selector = ModelSelector()
        model = selector._get_model_for_strategy("unknown_strategy")

        assert model == selector.default_model

    def test_none_strategy_returns_default(self):
        """Test None strategy returns default model."""
        selector = ModelSelector()
        model = selector._get_model_for_strategy(None)

        assert model == selector.default_model


class TestTaskStrategies:
    """Test TASK_STRATEGIES mapping."""

    def test_task_strategies_is_dict(self):
        """Test TASK_STRATEGIES is a dictionary."""
        assert isinstance(ModelSelector.TASK_STRATEGIES, dict)

    def test_all_defined_tasks_have_strategies(self):
        """Test all expected tasks are defined."""
        expected_tasks = ["categorize", "summarize", "reason", "complex"]

        for task in expected_tasks:
            assert task in ModelSelector.TASK_STRATEGIES

    def test_task_strategies_values_are_valid(self):
        """Test all strategy values are valid."""
        valid_strategies = ["fast", "advanced", "ultra"]

        for task, strategy in ModelSelector.TASK_STRATEGIES.items():
            assert strategy in valid_strategies, f"Invalid strategy '{strategy}' for task '{task}'"

    def test_categorize_maps_to_advanced(self):
        """Test categorize task maps to advanced strategy."""
        assert ModelSelector.TASK_STRATEGIES["categorize"] == "advanced"

    def test_summarize_maps_to_advanced(self):
        """Test summarize task maps to advanced strategy."""
        assert ModelSelector.TASK_STRATEGIES["summarize"] == "advanced"

    def test_reason_maps_to_advanced(self):
        """Test reason task maps to advanced strategy."""
        assert ModelSelector.TASK_STRATEGIES["reason"] == "advanced"

    def test_complex_maps_to_ultra(self):
        """Test complex task maps to ultra strategy."""
        assert ModelSelector.TASK_STRATEGIES["complex"] == "ultra"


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

    def test_get_available_models_returns_exactly_four_keys(self):
        """Test returns exactly 4 model keys."""
        selector = ModelSelector()
        models = selector.get_available_models()

        assert len(models) == 4

    def test_get_available_models_values_are_strings(self):
        """Test all model values are strings."""
        selector = ModelSelector()
        models = selector.get_available_models()

        for strategy, model in models.items():
            assert isinstance(model, str)
            assert len(model) > 0

    def test_get_available_models_matches_instance_attributes(self):
        """Test returned models match instance attributes."""
        selector = ModelSelector()
        models = selector.get_available_models()

        assert models["default"] == selector.default_model
        assert models["fast"] == selector.fast_model
        assert models["advanced"] == selector.advanced_model
        assert models["ultra"] == selector.ultra_model

    @patch("daily.llm.model_selector.settings")
    def test_get_available_models_with_custom_config(self, mock_settings):
        """Test get_available_models with custom configuration."""
        mock_settings.ollama_default_model = "custom:1b"
        mock_settings.ollama_model_fast = "custom:fast"
        mock_settings.ollama_model_advanced = "custom:advanced"
        mock_settings.ollama_model_ultra = "custom:ultra"

        selector = ModelSelector()
        models = selector.get_available_models()

        assert models["default"] == "custom:1b"
        assert models["fast"] == "custom:fast"
        assert models["advanced"] == "custom:advanced"
        assert models["ultra"] == "custom:ultra"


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

        # Should return same model for same task (deterministic)
        assert model1 == model2

    def test_select_model_function_with_all_task_types(self):
        """Test convenience function with all task types."""
        tasks = ["categorize", "summarize", "reason", "complex"]

        for task in tasks:
            model = select_model(task)
            assert isinstance(model, str)
            assert len(model) > 0

    def test_select_model_function_with_unknown_task(self):
        """Test convenience function with unknown task."""
        model = select_model("unknown_task")

        assert isinstance(model, str)
        # Should return default model
        selector = ModelSelector()
        assert model == selector.default_model


class TestLoggingBehavior:
    """Test logging behavior."""

    @patch("daily.llm.model_selector.logger")
    def test_initialization_logs_debug_message(self, mock_logger):
        """Test initialization logs debug message with model config."""
        selector = ModelSelector()

        mock_logger.debug.assert_called_once()
        call_args = mock_logger.debug.call_args[0][0]
        assert "ModelSelector initialized" in call_args

    @patch("daily.llm.model_selector.logger")
    def test_select_model_logs_debug_message(self, mock_logger):
        """Test select_model logs debug message."""
        selector = ModelSelector()
        mock_logger.reset_mock()  # Clear initialization log

        selector.select_model("categorize")

        # Should have logged the selection
        assert mock_logger.debug.called
        call_args = mock_logger.debug.call_args[0][0]
        assert "Selected model" in call_args
        assert "categorize" in call_args

    @patch("daily.llm.model_selector.logger")
    def test_unknown_task_logs_warning(self, mock_logger):
        """Test unknown task logs warning."""
        selector = ModelSelector()
        mock_logger.reset_mock()

        selector.select_model("unknown_task_type")

        mock_logger.warning.assert_called_once()
        call_args = mock_logger.warning.call_args[0][0]
        assert "Unknown task" in call_args
        assert "unknown_task_type" in call_args


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_select_model_with_special_characters(self):
        """Test task type with special characters."""
        selector = ModelSelector()
        model = selector.select_model("task@#$%")

        # Should return default for unknown task
        assert model == selector.default_model

    def test_select_model_with_numbers(self):
        """Test task type with numbers."""
        selector = ModelSelector()
        model = selector.select_model("task123")

        assert model == selector.default_model

    def test_select_model_with_unicode(self):
        """Test task type with unicode characters."""
        selector = ModelSelector()
        model = selector.select_model("categorize_🚀")

        assert model == selector.default_model

    @patch("daily.llm.model_selector.settings")
    def test_all_models_same_configuration(self, mock_settings):
        """Test when all models are configured to the same value."""
        mock_settings.ollama_default_model = "unified:model"
        mock_settings.ollama_model_fast = "unified:model"
        mock_settings.ollama_model_advanced = "unified:model"
        mock_settings.ollama_model_ultra = "unified:model"

        selector = ModelSelector()

        # All tasks should return same model
        assert selector.select_model("categorize") == "unified:model"
        assert selector.select_model("summarize") == "unified:model"
        assert selector.select_model("complex") == "unified:model"

    def test_multiple_selector_instances_independent(self):
        """Test multiple selector instances are independent."""
        selector1 = ModelSelector()
        selector2 = ModelSelector()

        # Should have same values (from settings)
        assert selector1.default_model == selector2.default_model

        # But be different objects
        assert selector1 is not selector2


class TestIntegration:
    """Integration tests for model selection workflow."""

    def test_full_workflow_categorize_task(self):
        """Test complete workflow for categorization task."""
        selector = ModelSelector()

        # Get model for task
        model = selector.select_model("categorize")

        # Verify it's the advanced model
        assert model == selector.advanced_model

        # Verify it's in available models
        available = selector.get_available_models()
        assert model in available.values()

    def test_full_workflow_complex_task(self):
        """Test complete workflow for complex task."""
        selector = ModelSelector()

        model = selector.select_model("complex")

        # Should use ultra model
        assert model == selector.ultra_model

        available = selector.get_available_models()
        assert model in available.values()

    def test_convenience_function_matches_selector(self):
        """Test convenience function produces same result as selector."""
        selector = ModelSelector()

        task = "summarize"
        model_from_selector = selector.select_model(task)
        model_from_function = select_model(task)

        assert model_from_selector == model_from_function

    @patch("daily.llm.model_selector.settings")
    def test_real_world_configuration(self, mock_settings):
        """Test with realistic model configuration."""
        mock_settings.ollama_default_model = "llama3.2:3b"
        mock_settings.ollama_model_fast = "llama3.2:1b"
        mock_settings.ollama_model_advanced = "llama3.1:8b"
        mock_settings.ollama_model_ultra = "qwen2.5:14b"

        selector = ModelSelector()

        # Test each task gets appropriate model
        assert selector.select_model("categorize") == "llama3.1:8b"
        assert selector.select_model("summarize") == "llama3.1:8b"
        assert selector.select_model("reason") == "llama3.1:8b"
        assert selector.select_model("complex") == "qwen2.5:14b"
        assert selector.select_model("unknown") == "llama3.2:3b"
