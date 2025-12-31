"""
Model selection logic for different LLM tasks.

Path: src/daily/llm/model_selector.py
"""

from daily.config.settings import settings
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class ModelSelector:
    """
    Intelligent model selection based on task requirements.

    Chooses appropriate Ollama model based on:
    - Task complexity (categorization vs summarization)
    - Model capabilities (fast vs advanced)
    - Availability in settings

    Examples:
        >>> selector = ModelSelector()
        >>> selector.select_model("categorize")
        'llama3.1:8b'
        >>> selector.select_model("summarize")
        'qwen2.5:14b'
    """

    # Task-to-model mapping strategy
    TASK_STRATEGIES = {
        "categorize": "advanced",   # Simple classification
        "summarize": "advanced",       # Requires understanding
        "reason": "advanced",       # Complex tasks
        "complex": "ultra",           # Need more thinking, analytics.
    }

    def __init__(self):
        """Initialize model selector with settings."""
        self.default_model = settings.ollama_default_model
        self.fast_model = settings.ollama_model_fast or self.default_model
        self.advanced_model = settings.ollama_model_advanced or self.default_model
        self.ultra_model = settings.ollama_model_ultra or self.default_model

        logger.debug(
            f"ModelSelector initialized: "
            f"fast={self.fast_model}, "
            f"advanced={self.advanced_model}, "
            f"ultra={self.ultra_model}"
        )


    def select_model(self, task_type: str) -> str:
        """
        Select optimal model for given task.

        Args:
            task_type: Task identifier (categorize, summarize, reason, complex)

        Returns:
            Model name string

        Raises:
            ValueError: If task_type unknown

        Examples:
            >>> selector = ModelSelector()
            >>> selector.select_model("categorize")
            'llama3.1:8b'
        """
        # Normalize task type
        task_normalized = task_type.lower().strip()

        # Get strategy for task
        strategy = self.TASK_STRATEGIES.get(task_normalized)


        if strategy is None:
            logger.warning(f"Unknown task '{task_type}', using default model")
            return self.default_model

        # Map strategy to model
        model = self._get_model_for_strategy(strategy)

        logger.debug(f"Selected model '{model}' for task '{task_type}'")
        return model


    def _get_model_for_strategy(self, strategy: str) -> str:
        """
        Get model name for strategy.

        Args:
            strategy: Strategy identifier (fast, advanced, ultra)

        Returns:
            Model name
        """
        if strategy == "fast":
            return self.fast_model
        elif strategy == "advanced":
            return self.advanced_model
        elif strategy == "ultra":
            return self.ultra_model
        else:
            return self.default_model


    def get_available_models(self) -> dict[str, str]:
        """
        Get all configured models.

        Returns:
            Dict mapping strategy to model name

        Examples:
            >>> selector = ModelSelector()
            >>> models = selector.get_available_models()
            >>> "fast" in models
            True
        """
        return {
            "default": self.default_model,
            "fast": self.fast_model,
            "advanced": self.advanced_model,
            "ultra": self.ultra_model,
        }

def select_model(task_type: str) -> str:
    """
    Convenience function for quick model selection.

    Args:
        task_type: Task identifier

    Returns:
        Model name

    Examples:
        >>> select_model("categorize")
        'llama3.2:3b'
    """
    selector = ModelSelector()
    return selector.select_model(task_type)
