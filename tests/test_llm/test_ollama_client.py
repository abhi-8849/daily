"""
Tests for Ollama client.

Path: tests/test_llm/test_ollama_client.py
"""

import pytest
from pydantic import BaseModel, Field
from unittest.mock import Mock, patch, MagicMock
import json

from daily.llm.ollama_client import (
    OllamaClient,
    OllamaConfig,
    OllamaResponse,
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
        # Valid temperatures
        config1 = OllamaConfig(temperature=0.0)
        assert config1.temperature == 0.0

        config2 = OllamaConfig(temperature=2.0)
        assert config2.temperature == 2.0

        # Invalid temperatures should raise validation error
        with pytest.raises(Exception):
            OllamaConfig(temperature=3.0)

        with pytest.raises(Exception):
            OllamaConfig(temperature=-0.1)

    def test_timeout_validation(self):
        """Test timeout must be in valid range."""
        config = OllamaConfig(timeout=30)
        assert config.timeout == 30

        with pytest.raises(Exception):
            OllamaConfig(timeout=5)


class TestOllamaResponse:
    """Test OllamaResponse model."""

    def test_response_creation(self):
        """Test creating response object."""
        response = OllamaResponse(
            text="Test response",
            model="llama3.1:8b",
            tokens_used=100
        )

        assert response.text == "Test response"
        assert response.model == "llama3.1:8b"
        assert response.tokens_used == 100

    def test_response_optional_tokens(self):
        """Test response with optional tokens field."""
        response = OllamaResponse(
            text="Test",
            model="llama3.1:8b"
        )

        assert response.tokens_used is None


class TestOllamaClient:
    """Test Ollama client functionality with mocked dependencies."""

    @pytest.fixture
    def mock_client(self):
        """Create mock client for testing without Ollama server."""
        with patch('httpx.Client') as mock_http:
            client = OllamaClient()
            client.client = mock_http.return_value
            yield client

    def test_client_initialization(self):
        """Test client initializes correctly."""
        client = OllamaClient()
        assert client.config.model == "llama3.1:8b"
        assert client.config.timeout == 60

    def test_client_custom_config(self):
        """Test client with custom config."""
        config = OllamaConfig(model="llama3.2:3b", temperature=0.5)
        client = OllamaClient(config)

        assert client.config.model == "llama3.2:3b"
        assert client.config.temperature == 0.5

    def test_generate_mocked(self, mock_client):
        """Test generate method with mocked HTTP."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Test response text",
            "eval_count": 50
        }
        mock_response.status_code = 200
        mock_client.client.post.return_value = mock_response

        response = mock_client.generate(prompt="Test prompt")

        assert response.text == "Test response text"
        assert response.tokens_used == 50
        assert response.model == "llama3.1:8b"

        mock_client.client.post.assert_called_once()

    def test_generate_with_system_prompt_mocked(self, mock_client):
        """Test generate with system prompt."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Ahoy matey!",
            "eval_count": 10
        }
        mock_client.client.post.return_value = mock_response

        response = mock_client.generate(
            prompt="Hello",
            system_prompt="You are a pirate"
        )

        assert response.text == "Ahoy matey!"

        call_args = mock_client.client.post.call_args
        payload = call_args.kwargs['json']
        assert payload['system'] == "You are a pirate"

    def test_generate_with_temperature_override(self, mock_client):
        """Test generate with temperature override."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Test",
            "eval_count": 5
        }
        mock_client.client.post.return_value = mock_response

        mock_client.generate(prompt="Test", temperature=0.8)

        call_args = mock_client.client.post.call_args
        payload = call_args.kwargs['json']
        assert payload['options']['temperature'] == 0.8

    def test_generate_with_model_override(self, mock_client):
        """Test generate with model override."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "Test",
            "eval_count": 5
        }
        mock_client.client.post.return_value = mock_response

        response = mock_client.generate(prompt="Test", model="llama3.2:3b")

        call_args = mock_client.client.post.call_args
        payload = call_args.kwargs['json']
        assert payload['model'] == "llama3.2:3b"
        assert response.model == "llama3.2:3b"

    def test_generate_structured_mocked(self, mock_client):
        """Test structured generation with mock."""

        class TestSchema(BaseModel):
            answer: int = Field(description="The answer")
            reasoning: str = Field(description="Explanation")

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": '{"answer": 12, "reasoning": "5 + 7 = 12"}',
            "eval_count": 20
        }
        mock_client.client.post.return_value = mock_response

        result = mock_client.generate_structured(
            prompt="What is 5 + 7?",
            schema=TestSchema
        )

        assert isinstance(result, TestSchema)
        assert result.answer == 12
        assert "12" in result.reasoning

    def test_generate_structured_with_markdown_mocked(self, mock_client):
        """Test structured generation handles markdown code blocks."""

        class TestSchema(BaseModel):
            value: str

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": '```json\n{"value": "test"}\n```',
            "eval_count": 10
        }
        mock_client.client.post.return_value = mock_response

        result = mock_client.generate_structured(
            prompt="Test",
            schema=TestSchema
        )

        assert result.value == "test"

    def test_generate_structured_with_markdown_no_language(self, mock_client):
        """Test structured generation handles markdown without language tag."""

        class TestSchema(BaseModel):
            value: str

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": '```\n{"value": "test"}\n```',
            "eval_count": 10
        }
        mock_client.client.post.return_value = mock_response

        result = mock_client.generate_structured(
            prompt="Test",
            schema=TestSchema
        )

        assert result.value == "test"

    def test_generate_structured_retry_mocked(self, mock_client):
        """Test structured generation retries on invalid JSON."""

        class TestSchema(BaseModel):
            value: int

        mock_response1 = MagicMock()
        mock_response1.json.return_value = {
            "response": "invalid json",
            "eval_count": 10
        }

        mock_response2 = MagicMock()
        mock_response2.json.return_value = {
            "response": '{"value": 42}',
            "eval_count": 15
        }

        mock_client.client.post.side_effect = [mock_response1, mock_response2]

        result = mock_client.generate_structured(
            prompt="Test",
            schema=TestSchema,
            max_retries=2
        )

        assert result.value == 42
        assert mock_client.client.post.call_count == 2

    def test_generate_structured_fails_after_retries_mocked(self, mock_client):
        """Test structured generation raises error after max retries."""

        class TestSchema(BaseModel):
            value: int

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": "always invalid",
            "eval_count": 10
        }
        mock_client.client.post.return_value = mock_response

        with pytest.raises(ValueError, match="Could not generate valid structured output"):
            mock_client.generate_structured(
                prompt="Test",
                schema=TestSchema,
                max_retries=2
            )

        assert mock_client.client.post.call_count == 3

    def test_test_connection_success_mocked(self, mock_client):
        """Test connection check success."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_client.client.get.return_value = mock_response

        assert mock_client.test_connection() == True

    def test_test_connection_failure_mocked(self, mock_client):
        """Test connection check failure."""
        mock_client.client.get.side_effect = Exception("Connection failed")

        assert mock_client.test_connection() == False

    def test_get_ollama_client_helper(self):
        """Test convenience function."""
        client = get_ollama_client("llama3.2:3b")

        assert client.config.model == "llama3.2:3b"
        assert isinstance(client, OllamaClient)
