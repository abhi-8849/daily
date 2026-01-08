"""
Ollama LLM client for agent reasoning.

This module handles all interactions with the local Ollama server.
It provides both raw text generation and structured JSON output parsing.

Path: src/daily/llm/ollama_client.py
"""

import json
import re

import httpx
from pydantic import BaseModel, Field, ValidationError

from daily.utils.logger import get_logger
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = get_logger(__name__)


class OllamaConfig(BaseModel):
    """
    Configuration for Ollama client.

    Attributes:
        base_url: Ollama server URL (default: http://localhost:11434)
        model: Model name to use (e.g., "llama3.1:8b")
        temperature: Sampling temperature (0.0 = deterministic, 1.0 = creative)
        timeout: Request timeout in seconds
    """

    base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL"
    )
    model: str = Field(
        default="llama3.1:8b",
        description="Model to use for generation"
    )
    temperature: float = Field(
        default=0.1,  # Low temperature for agent reasoning (we want consistency)
        ge=0.0,
        le=2.0,
        description="Sampling temperature"
    )
    timeout: int = Field(
        default=60,
        ge=10,
        le=300,
        description="Request timeout in seconds"
    )


class OllamaResponse(BaseModel):
    """
    Parsed response from Ollama.

    Attributes:
        text: Raw text output from model
        model: Model that generated the response
        tokens_used: Approximate token count (if available)
    """

    text: str = Field(description="Generated text")
    model: str = Field(description="Model used")
    tokens_used: int | None = Field(
        default=None,
        description="Tokens used (if available)"
    )


class OllamaClient:
    """
    Client for interacting with local Ollama server.

    This class handles:
    - Raw text generation
    - Structured JSON output parsing
    - Automatic retries on failure
    - Proper error handling

    Example:
        >>> client = OllamaClient(OllamaConfig(model="llama3.1:8b"))
        >>> response = client.generate("What is 2+2?")
        >>> print(response.text)
        "4"
    """

    def __init__(self, config: OllamaConfig | None = None):
        """
        Initialize Ollama client.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or OllamaConfig()
        self.client = httpx.AsyncClient(timeout=self.config.timeout)

        logger.info(
            f"Initialized OllamaClient with model: {self.config.model}"
        )

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()


    @retry(
        # Retry on connection errors (e.g., Ollama not running)
        retry=retry_if_exception_type(httpx.ConnectError),
        # Try max 3 times
        stop=stop_after_attempt(3),
        # Wait 1s, 2s, 4s between retries (exponential backoff)
        wait=wait_exponential(multiplier=1, min=1, max=10),
        # Log each retry attempt
        before_sleep=lambda retry_state: logger.warning(
            f"Retry attempt {retry_state.attempt_number} after error"
        )
    )
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float | None = None,
        model: str | None = None
    ) -> OllamaResponse:
        """
        Generate text from prompt.

        This is the core method that talks to Ollama. It:
        1. Builds the request payload
        2. Sends POST to Ollama API
        3. Handles streaming response
        4. Returns parsed response

        Args:
            prompt: User prompt/question
            system_prompt: Optional system instructions (e.g., "You are a helpful agent")
            temperature: Override default temperature

        Returns:
            OllamaResponse with generated text

        Raises:
            httpx.ConnectError: If Ollama server is not running
            httpx.HTTPStatusError: If API returns error status

        Example:
            >>> response = client.generate(
            ...     prompt="Summarize this article: ...",
            ...     system_prompt="You are a news summarizer"
            ... )
        """
        logger.debug(f"Generating with prompt length: {len(prompt)}")

        model = model or self.config.model

        # Build request payload (Ollama API format)
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,  # We want full response at once
            "options": {
                "temperature": temperature or self.config.temperature,
            }
        }

        # Add system prompt if provided
        if system_prompt:
            payload["system"] = system_prompt

        try:
            # Send POST request to Ollama
            response = await self.client.post(
                f"{self.config.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()  # Raise exception for 4xx/5xx

            # Parse JSON response
            data = response.json()

            # Extract generated text
            generated_text = data.get("response", "")

            logger.debug(f"Generated {len(generated_text)} characters")

            return OllamaResponse(
                text=generated_text,
                model=model,
                tokens_used=data.get("eval_count")  # Token count if available
            )

        except httpx.ConnectError as e:
            logger.error(f"Cannot connect to Ollama at {self.config.base_url}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama API error: {e.response.status_code}")
            raise

    async def generate_structured(
        self,
        prompt: str,
        schema: type[BaseModel],
        system_prompt: str | None = None,
        max_retries: int = 2,
        model: str | None = None
    ) -> BaseModel:
        """
        Generate structured output matching a Pydantic schema.

        This is crucial for agents! It ensures LLM returns valid JSON.

        How it works:
        1. Tell LLM to output JSON matching schema
        2. Generate response
        3. Try to parse as JSON
        4. Validate against Pydantic schema
        5. If parsing fails, retry with more explicit instructions

        Args:
            prompt: User prompt
            schema: Pydantic model class to validate against
            system_prompt: Optional system instructions
            max_retries: How many times to retry if parsing fails

        Returns:
            Instance of schema class with validated data

        Raises:
            ValueError: If cannot generate valid JSON after retries

        Example:
            >>> class Action(BaseModel):
            ...     tool: str
            ...     input: Dict[str, Any]
            >>>
            >>> action = client.generate_structured(
            ...     prompt="I need to search for news",
            ...     schema=Action
            ... )
            >>> print(action.tool)  # "search_tool"
        """
        # Build schema description for LLM
        schema_json = schema.model_json_schema()
        schema_str = json.dumps(schema_json, indent=2)

        # Craft system prompt that enforces JSON output
        full_system_prompt = system_prompt or ""
        full_system_prompt += f"""

            You MUST respond with ONLY valid JSON matching this schema:
            {schema_str}

            Rules:
            1. Output ONLY the JSON object, nothing else
            2. No markdown code blocks (no ```json)
            3. No explanation before or after
            4. Ensure all required fields are present
            """

        for attempt in range(max_retries + 1):
            raw_text = ""
            try:
                logger.debug(f"Structured generation attempt {attempt + 1}")

                response = await self.generate(
                    prompt=prompt,
                    system_prompt=full_system_prompt,
                    temperature=0.3,
                    model=model
                )

                raw_text = response.text.strip()
                # It replaces actual newlines/tabs inside the text with a standard space
                raw_text = re.sub(r'[\x00-\x1F\x7F]', ' ', raw_text)


                # Clean markdown blocks
                if raw_text.startswith("```"):
                    raw_text = raw_text.split("```")[1]
                    if raw_text.startswith("json"):
                        raw_text = raw_text[4:]
                    raw_text = raw_text.strip()

                # Parse JSON
                data = json.loads(raw_text, strict=False)
                #data = json.loads(raw_text)

                # Validate against schema
                return  schema.model_validate(data)

            except json.JSONDecodeError as e:
                logger.error(f"❌ JSON DECODE ERROR on attempt {attempt + 1}")
                logger.error(f"Error Details: {str(e)}")
                # Log the character where it failed
                snippet = raw_text[max(0, e.pos-20):min(len(raw_text), e.pos+20)]
                logger.error(f"Error near text: '...{snippet}...'")

                if attempt == max_retries:
                    raise ValueError(f"Final JSON Decode failure: {e}")

            except ValidationError as e:
                logger.error(f"❌ PYDANTIC VALIDATION ERROR on attempt {attempt + 1}")
                # This specifically tells you which field (e.g. 'category') failed
                logger.error(f"Validation Failures: {e.errors()}")

                if attempt == max_retries:
                    raise ValueError(f"Final Validation failure: {e}")

            except Exception as e:
                logger.error(f"❌ UNEXPECTED ERROR: {type(e).__name__}: {e}")
                raise

    async def test_connection(self) -> bool:
        """
        Test if Ollama server is reachable.

        Returns:
            True if connected, False otherwise
        """
        try:
            response = await self.client.get(f"{self.config.base_url}/api/tags")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama connection test failed: {e}")
            return False


# Convenience function for quick use
def get_ollama_client(model: str = "llama3.1:8b") -> OllamaClient:
    """
    Get a pre-configured Ollama client.

    Args:
        model: Model name to use

    Returns:
        Configured OllamaClient instance

    Example:
        >>> client = get_ollama_client("llama3.2:3b")
    """
    config = OllamaConfig(model=model)
    return OllamaClient(config)
