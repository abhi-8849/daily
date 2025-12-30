"""
Tests for LLMReasoner tool.

Path: tests/test_tools/test_llm_reasoner.py
"""

from unittest.mock import Mock, patch

import pytest

from daily.models.article import Article
from daily.tools.llm_reasoner import LLMReasoner, CategoryResult, SummaryResult


class TestLLMReasonerInitialization:
    """Test LLMReasoner initialization."""

    def test_default_initialization(self):
        """Test reasoner initializes with defaults."""
        reasoner = LLMReasoner()

        assert reasoner.name == "LLM reasoner"
        assert "Ollama" in reasoner.description
        assert reasoner.client is not None
        assert reasoner.prompts_dir.exists()


class TestCategoryResult:
    """Test CategoryResult model."""

    def test_valid_category_result(self):
        """Test valid category result."""
        result = CategoryResult(
            category="Finance",
            confidence=0.95,
            reasoning="Article discusses banking"
        )

        assert result.category == "Finance"
        assert result.confidence == 0.95
        assert "banking" in result.reasoning

    def test_confidence_out_of_range(self):
        """Test confidence validation."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            CategoryResult(
                category="Finance",
                confidence=1.5,  # > 1.0
                reasoning="Test"
            )


class TestSummaryResult:
    """Test SummaryResult model."""

    def test_valid_summary_result(self):
        """Test valid summary result."""
        result = SummaryResult(
            summary="This is a test summary that is longer than 50 characters and contains the main points.",
            word_count=15
        )

        assert len(result.summary) >= 50
        assert result.word_count == 15

    def test_summary_too_short(self):
        """Test summary length validation."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SummaryResult(
                summary="Too short",
                word_count=2
            )


class TestCategorize:
    """Test article categorization."""

    @pytest.mark.asyncio
    async def test_categorize_success(self, mocker):
        """Test successful categorization."""
        reasoner = LLMReasoner()

        article = Article(
            title="Bank reports fraud",
            content="A major bank has reported a significant fraud case...",
            url="https://example.com/article"
        )

        # Mock LLM response
        mock_result = CategoryResult(
            category="Finance",
            confidence=0.92,
            reasoning="Article discusses banking fraud"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        # Categorize
        result = await reasoner.categorize(article)

        assert result.category == "Finance"
        assert result.confidence == 0.92
        assert "fraud" in result.reasoning.lower()


class TestSummarize:
    """Test article summarization."""

    @pytest.mark.asyncio
    async def test_summarize_success(self, mocker):
        """Test successful summarization."""
        reasoner = LLMReasoner()

        article = Article(
            title="Market Update",
            content="Stock markets rallied today on positive economic news. The Dow Jones rose 200 points...",
            url="https://example.com/article"
        )

        # Mock LLM response
        mock_result = SummaryResult(
            summary="Stock markets surged on positive economic indicators, with major indices posting gains.",
            word_count=12
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        # Summarize
        result = await reasoner.summarize(article)

        assert len(result.summary) >= 50
        assert result.word_count == 12

    @pytest.mark.asyncio
    async def test_summarize_updates_article(self, mocker):
        """Test summarization updates article model."""
        reasoner = LLMReasoner()

        article = Article(
            title="Tech Announcement",
            content="A major tech company announced a new product today...",
            url="https://example.com/article"
        )

        # Mock LLM response
        mock_result = SummaryResult(
            summary="A leading technology company unveiled its latest innovation, promising significant improvements over previous models.",
            word_count=15
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        # Execute through action
        result = await reasoner.execute("summarize", article)

        assert result.success is True
        assert article.summary is not None
        assert len(article.summary) >= 50


class TestExecute:
    """Test execute dispatcher."""

    # @pytest.mark.asyncio
    # async def test_execute_categorize_action(self, mocker):
    #     """Test execute with categorize action."""
    #     reasoner = LLMReasoner()

    #     article = Article(
    #         title="Test",
    #         content="Content that is longer than 50 characters here.........",
    #         url="https://example.com/test"
    #     )

    #     mock_result = CategoryResult(
    #         category="Technology & Innovation",
    #         confidence=0.85,
    #         reasoning="Tech article"
    #     )

    #     mocker.patch.object(
    #         reasoner.client,
    #         'generate_structured',
    #         return_value=mock_result
    #     )

    #     result = await reasoner.execute("categorize", article)

    #     assert result.success is True
    #     assert result.data["category"] == "Technology & Innovation"
    #     assert result.data["confidence"] == 0.85

    @pytest.mark.asyncio
    async def test_execute_summarize_action(self, mocker):
        """Test execute with summarize action."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test",
            content="Content that is longer than 50 characters here for testing.",
            url="https://example.com/test"
        )

        mock_result = SummaryResult(
            summary="This is a test summary that is definitely longer than 50 characters.",
            word_count=12
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("summarize", article)

        assert result.success is True
        assert result.data["word_count"] == 12

    @pytest.mark.asyncio
    async def test_execute_unknown_action(self):
        """Test execute with unknown action."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test",
            content="Content longer than 50 characters..................",
            url="https://example.com/test"
        )

        result = await reasoner.execute("unknown", article)

        assert result.success is False
        assert "Unknown action" in result.error


class TestPromptTemplates:
    """Test prompt template loading."""

    def test_categorization_prompt_exists(self):
        """Test categorization prompt file exists."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "categorization_v1.txt"

        assert prompt_file.exists()
        content = prompt_file.read_text()
        assert "{categories}" in content
        assert "{title}" in content
        assert "{content}" in content

    def test_summarization_prompt_exists(self):
        """Test summarization prompt file exists."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "summarization_v1.txt"

        assert prompt_file.exists()
        content = prompt_file.read_text()
        assert "{title}" in content
        assert "{content}" in content
