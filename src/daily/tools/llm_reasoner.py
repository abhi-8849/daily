
"""
LLM reasoning tool for article categorization and summarization.

Path: src/daily/tools/llm_reasoner.py
"""

import asyncio
from pathlib import Path

from pydantic import BaseModel, Field

from daily.config.settings import settings
from daily.config.categories import ALL_SUBCATEGORIES
from daily.llm.ollama_client import OllamaClient
from daily.llm.model_selector import ModelSelector
from daily.models.article import Article
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class CategoryResult(BaseModel):
    """
    Structured output for categorization.

    Attributes:
        category: Assigned category name
        confidence: Confidence score (0.0-1.0)
        reasoning: Brief explanation of choice
    """
    category: str = Field(description="Category Name")
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence Score"
    )
    reasoning: str = Field(description="Brief Reasoning")


class SummaryResult(BaseModel):
    """
    Structured output for summarization.

    Attributes:
        summary: Generated summary text
        word_count: Number of words in summary
    """
    summary: str = Field(
        min_length=80,
        max_length=2000,
        description="Concise article summary (50-200 words)"
    )
    word_count: int = Field(
        ge=50, le=200,
        description="EXACT word count of summary"
    )


class LLMReasoner(BaseTool):
    """
    Tool for LLM-based article categorization and summarization.

    Uses Ollama for local inference with structured JSON output.

    Example:
        >>> reasoner = LLMReasoner()
        >>> result = await reasoner.execute(action="categorize", article=article)
        >>> category = result.data["category"]

    """

    def __init__(self):
        """Initialize LLM reasoner with Ollama client."""
        self.model_selector = ModelSelector()
        self.client = OllamaClient()
        self.prompts_dir = Path(__file__).parent.parent / "prompts"


    @property
    def name(self) -> str:
        """ Get tool name"""
        return "LLM reasoner"

    @property
    def description(self) -> str:
        """ Get tool description"""
        return "Categorizes and summarizes using Ollama LLM"

    async def execute(self, action: str, article: Article, model: str | None = None) -> ToolResult:
        """
        Execute LLM reasoning action.

        Args:
            action: "categorize" or "summarize"
            article: Article to process

        Returns:
            ToolResult with categorization or summarization data

        Example:
            >>> result = await reasoner.execute("categorize", article)
        """
        try:
            if action == "categorize":
                return await self._categorize_action(article, model)
            if action == "summarize":
                return await self._summarize_action(article, model)
            else:
                return ToolResult(
                    success=False,
                    data=None,
                    error=f"Unknown action: {action}"
                )

        except Exception as e:
            logger.error(f"LLM reasoning failed: {e}")
            return ToolResult(success=False, data=None, error=str(e))


    async def _categorize_action(self, article: Article, model: str | None = None) -> ToolResult:
        """
        Categorize article.
        """
        if model is None:
            model = self.model_selector.select_model("categorize")

        category_result = await self.categorize(article, model)
        return ToolResult(
            success=True,
            data={
                "category": category_result.category,
                "confidence": category_result.confidence,
                "reasoning": category_result.reasoning
            },
            error=None
        )

    async def _summarize_action(self, article: Article, model: str | None = None) -> ToolResult:
        """
        Summarize article.
        """

        if model is None:
            model = self.model_selector.select_model("summarize")

        summary_result = await self.summarize(article, model)

        # Update article
        article.summary = summary_result.summary

        return ToolResult(
            success=True,
            data={
            "summary": summary_result.summary,
            "word_count": summary_result.word_count
            },
            error=None
        )


    async def categorize(self, article: Article, model: str | None = None) -> CategoryResult:
        """
        Categorize article into predefined categories.

        Args:
            article: Article to categorize

        Returns:
            CategoryResult with category, confidence, reasoning

        Example:
            >>> result = await reasoner.categorize(article)
            >>> result.category
            'Finance & Markets'
        """

        # Load prompt templates
        prompt_file = self.prompts_dir / "categorization_v1.txt"
        prompt_template = prompt_file.read_text()

        description = article.description

        # Format categories for prompt
        categories_str = "\n".join([f"- {cat}" for cat in ALL_SUBCATEGORIES])

        # Format prompt WITHOUT title
        prompt = prompt_template.format(
            categories=categories_str,
            description=description
        )

        logger.debug(f"Categorizing article: {description[:50]}...")

        # Get structured output from LLM
        result = await self.client.generate_structured(
            prompt=prompt,
            schema=CategoryResult,
            system_prompt="You are a news article categorization expert.",
            model=model
        )

        logger.info(
            f"Categorized as {result.category} (confidence: {result.confidence:.2f})"
        )
        return result


    async def summarize(self, article: Article, model: str | None = None) -> SummaryResult:
        """
        Generate article summary.

        Args:
            article: Article to summarize

        Returns:
            SummaryResult with summary and word count

        Example:
            >>> result = await reasoner.summarize(article)
            >>> len(result.summary.split())
            75
        """

        # Load prompt file
        prompt_file = self.prompts_dir / "summarization_v1.txt"
        prompt_template = prompt_file.read_text()

        # Format prompt
        prompt = prompt_template.format(
            title=article.title,
            content=article.content
        )


        # Get structured output from LLM
        result = await self.client.generate_structured(
            prompt=prompt,
            schema=SummaryResult,
            system_prompt="You are a news article summarization expert.",
            model=model
        )

        logger.info(f"Generated summary: {result.word_count} words")
        return result
