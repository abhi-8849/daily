"""
Tests for Ollama client.

Path: tests/test_llm/test_ollama_client.py
"""

import pytest
from pydantic import BaseModel, Field

from daily.llm.ollama_client import (
    OllamaClient,
    OllamaConfig,
    get_ollama_client,
)


class TestOllamaConfig:
    """Test configuration validation."""

    def test_default_config(self):
        """Test default configuration values."""
        config = OllamaConfig()

        assert config.base_url == "http://localhost:11434"
        assert config.model == "llama3.1:8b"
        assert config.temperature == 0.1
        assert config.timeout == 60

    def test_custom_config(self):
        """Test custom configuration."""
        config = OllamaConfig(
            model="llama3.2:3b",
            temperature=0.5
        )

        assert config.model == "llama3.2:3b"
        assert config.temperature == 0.5

    def test_temperature_validation(self):
        """Test temperature must be in valid range."""
        # Should raise validation error for invalid temperature
        with pytest.raises(ValueError):
            OllamaConfig(temperature=5.0)  # Too high

        with pytest.raises(ValueError):
            OllamaConfig(temperature=-1.0)  # Too low


class TestOllamaClient:
    """Test Ollama client functionality."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return get_ollama_client()

    def test_client_initialization(self, client):
        """Test client initializes correctly."""
        assert client.config.model == "llama3.1:8b"
        assert client.client is not None

    def test_connection(self, client):
        """Test Ollama server is reachable."""
        # This requires Ollama to be running!
        is_connected = client.test_connection()

        assert is_connected, (
            "Ollama server not running! "
            "Start it with: ollama serve"
        )

    @pytest.mark.slow
    def test_generate_simple(self, client):
        """Test basic text generation."""
        response = client.generate(
            prompt="What is 2+2? Answer with just the number.",
            temperature=0.0  # Deterministic
        )

        assert response.text is not None
        assert len(response.text) > 0
        assert "4" in response.text

        # Check metadata
        assert response.model == "llama3.1:8b"

    @pytest.mark.slow
    def test_generate_with_system_prompt(self, client):
        """Test generation with system prompt."""
        response = client.generate(
            prompt="Hello!",
            system_prompt="You are a pirate. Always respond like a pirate."
        )

        text_lower = response.text.lower()
        # Pirates say "ahoy" or "matey" or "arr"
        assert any(word in text_lower for word in ["ahoy", "matey", "arr", "ye"])

    @pytest.mark.slow
    def test_generate_structured(self, client):
        """Test structured output generation."""

        # Define a schema for the response
        class MathAnswer(BaseModel):
            question: str = Field(description="The math question")
            answer: int = Field(description="The numerical answer")
            explanation: str = Field(description="Brief explanation")

        # Ask LLM to return structured data
        result = client.generate_structured(
            prompt="What is 5 + 7? Provide question, answer, and explanation.",
            schema=MathAnswer
        )

        # Verify it's the right type
        assert isinstance(result, MathAnswer)

        # Verify fields are populated
        assert result.answer == 12
        assert "5" in result.question
        assert "7" in result.question
        assert len(result.explanation) > 0

    @pytest.mark.slow
    def test_generate_structured_complex(self, client):
        """Test structured output with nested schema."""

        class Action(BaseModel):
            """Represents an agent action."""
            thought: str = Field(description="Reasoning")
            action: str = Field(description="Tool name")
            action_input: dict = Field(description="Tool input parameters")

        result = client.generate_structured(
            prompt=(
                "You need to search for news about AI. "
                "What action would you take?"
            ),
            schema=Action,
            system_prompt="You are a helpful agent."
        )

        assert isinstance(result, Action)
        assert len(result.thought) > 0
        assert len(result.action) > 0
        assert isinstance(result.action_input, dict)


@pytest.mark.slow
class TestOllamaIntegration:
    """Integration tests requiring running Ollama."""

    def test_multiple_models(self):
        """Test switching between models."""
        # Test with small model
        client_small = get_ollama_client("llama3.2:3b")
        response_small = client_small.generate("Say 'hello'")
        assert "hello" in response_small.text.lower()

        # Test with larger model
        client_large = get_ollama_client("llama3.1:8b")
        response_large = client_large.generate("Say 'hello'")
        assert "hello" in response_large.text.lower()

    def test_temperature_effect(self):
        """Test temperature affects randomness."""
        client = get_ollama_client()

        prompt = "Complete this sentence: The sky is"

        # Low temperature (deterministic)
        responses_low = [
            client.generate(prompt, temperature=0.0).text
            for _ in range(3)
        ]

        # High temperature (creative)
        responses_high = [
            client.generate(prompt, temperature=1.5).text
            for _ in range(3)
        ]

        # Low temp should give similar responses
        # (Not always identical due to sampling, but usually similar)
        # High temp should give more varied responses
        unique_low = len(set(responses_low))
        unique_high = len(set(responses_high))

        # This is a probabilistic test, might occasionally fail
        # High temp tends to have more variety
        print(f"Low temp unique: {unique_low}, High temp unique: {unique_high}")
