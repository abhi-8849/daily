"""
Tests for LLMReasoner tool.

Path: tests/test_tools/test_llm_reasoner.py
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from pydantic import ValidationError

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

    def test_prompts_directory_location(self):
        """Test prompts directory is in correct location."""
        reasoner = LLMReasoner()

        assert reasoner.prompts_dir.name == "prompts"
        assert reasoner.prompts_dir.parent.name == "daily"


class TestCategoryResult:
    """Test CategoryResult model."""

    def test_valid_category_result(self):
        """Test valid category result."""
        result = CategoryResult(
            category="Fintech & Digital Banking > Digital Payments & UPI",
            confidence=0.95,
            reasoning="Article discusses UPI payments"
        )

        assert result.category == "Fintech & Digital Banking > Digital Payments & UPI"
        assert result.confidence == 0.95
        assert "UPI" in result.reasoning

    def test_confidence_minimum_valid(self):
        """Test confidence at minimum valid value."""
        result = CategoryResult(
            category="Finance",
            confidence=0.0,
            reasoning="Low confidence"
        )

        assert result.confidence == 0.0

    def test_confidence_maximum_valid(self):
        """Test confidence at maximum valid value."""
        result = CategoryResult(
            category="Finance",
            confidence=1.0,
            reasoning="High confidence"
        )

        assert result.confidence == 1.0

    def test_confidence_out_of_range_high(self):
        """Test confidence validation fails for values > 1.0."""
        with pytest.raises(ValidationError):
            CategoryResult(
                category="Finance",
                confidence=1.5,
                reasoning="Test"
            )

    def test_confidence_out_of_range_low(self):
        """Test confidence validation fails for values < 0.0."""
        with pytest.raises(ValidationError):
            CategoryResult(
                category="Finance",
                confidence=-0.1,
                reasoning="Test"
            )

    def test_required_fields(self):
        """Test all fields are required."""
        with pytest.raises(ValidationError):
            CategoryResult(category="Finance")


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

    def test_summary_minimum_length(self):
        """Test summary at minimum valid length."""
        summary = "a" * 50
        result = SummaryResult(
            summary=summary,
            word_count=1
        )

        assert len(result.summary) == 50

    def test_summary_too_short(self):
        """Test summary length validation fails for < 50 chars."""
        with pytest.raises(ValidationError):
            SummaryResult(
                summary="Too short",
                word_count=2
            )

    def test_summary_too_long(self):
        """Test summary length validation fails for > 3000 chars."""
        long_summary = "x" * 3001
        with pytest.raises(ValidationError):
            SummaryResult(
                summary=long_summary,
                word_count=500
            )

    def test_word_count_negative(self):
        """Test word_count validation fails for negative values."""
        with pytest.raises(ValidationError):
            SummaryResult(
                summary="This is a valid summary that is longer than 50 characters.",
                word_count=-5
            )

    def test_word_count_zero(self):
        """Test word_count can be zero."""
        result = SummaryResult(
            summary="This is a valid summary that is longer than 50 characters.",
            word_count=0
        )

        assert result.word_count == 0


class TestCategorize:
    """Test article categorization."""

    @pytest.mark.asyncio
    async def test_categorize_success(self, mocker):
        """Test successful categorization."""
        reasoner = LLMReasoner()

        article = Article(
            title="UPI payments surge in India",
            description="Digital payment platform UPI sees record transactions in December",
            url="https://example.com/article"
        )

        mock_result = CategoryResult(
            category="Fintech & Digital Banking > Digital Payments & UPI",
            confidence=0.92,
            reasoning="Article discusses UPI payment growth"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.categorize(article)

        assert result.category == "Fintech & Digital Banking > Digital Payments & UPI"
        assert result.confidence == 0.92
        assert "UPI" in result.reasoning

    @pytest.mark.asyncio
    async def test_categorize_uses_description_field(self, mocker):
        """Test categorization uses description field."""
        reasoner = LLMReasoner()

        article = Article(
            title="Breaking News",
            description="AI startup raises $100M for LLM development and research",
            url="https://example.com/article"
        )

        mock_result = CategoryResult(
            category="Artificial Intelligence & Machine Learning > Generative AI & LLMs",
            confidence=0.88,
            reasoning="LLM funding"
        )

        mock_generate = mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.categorize(article)

        assert mock_generate.called
        call_args = mock_generate.call_args
        prompt = call_args.kwargs['prompt']
        assert "AI startup raises $100M" in prompt

    @pytest.mark.asyncio
    async def test_categorize_with_custom_model(self, mocker):
        """Test categorization with custom model parameter."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test Article",
            description="Test description for categorization testing purposes",
            url="https://example.com/article"
        )

        mock_result = CategoryResult(
            category="General Business News > General Market Commentary",
            confidence=0.75,
            reasoning="General business"
        )

        mock_generate = mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.categorize(article, model="llama3.2:3b")

        call_args = mock_generate.call_args
        assert call_args.kwargs['model'] == "llama3.2:3b"

    @pytest.mark.asyncio
    async def test_categorize_loads_prompt_template(self, mocker):
        """Test categorization loads prompt template from file."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test",
            description="Test description for categorization",
            url="https://example.com/test"
        )

        mock_result = CategoryResult(
            category="General Business News > General Economic News",
            confidence=0.8,
            reasoning="Test"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.categorize(article)

        prompt_file = reasoner.prompts_dir / "categorization_v1.txt"
        assert prompt_file.exists()


class TestSummarize:
    """Test article summarization."""

    @pytest.mark.asyncio
    async def test_summarize_success(self, mocker):
        """Test successful summarization."""
        reasoner = LLMReasoner()

        article = Article(
            title="Market Update",
            description="Markets rallied today on positive news",
            content="Stock markets rallied today on positive economic news. The Dow Jones rose 200 points as investors reacted positively...",
            url="https://example.com/article"
        )

        mock_result = SummaryResult(
            summary="Stock markets surged on positive economic indicators, with major indices posting significant gains.",
            word_count=12
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.summarize(article)

        assert len(result.summary) >= 50
        assert result.word_count == 12

    @pytest.mark.asyncio
    async def test_summarize_uses_title_and_content(self, mocker):
        """Test summarization uses title and content fields."""
        reasoner = LLMReasoner()

        article = Article(
            title="AI Breakthrough",
            description="Scientists achieve AI breakthrough",
            content="Scientists achieve major breakthrough in AI research. The new model shows unprecedented performance across various benchmarks...",
            url="https://example.com/article"
        )

        mock_result = SummaryResult(
            summary="Researchers achieved a significant AI breakthrough with improved model performance across benchmarks.",
            word_count=13
        )

        mock_generate = mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.summarize(article)

        call_args = mock_generate.call_args
        prompt = call_args.kwargs['prompt']
        assert "AI Breakthrough" in prompt
        assert "Scientists achieve major breakthrough" in prompt

    @pytest.mark.asyncio
    async def test_summarize_loads_prompt_template(self, mocker):
        """Test summarization loads prompt template from file."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test Article",
            description="Test description for article",
            content="Test content that is definitely longer than 50 characters for proper validation.",
            url="https://example.com/test"
        )

        mock_result = SummaryResult(
            summary="Test summary that is also longer than 50 characters for validation.",
            word_count=10
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.summarize(article)

        prompt_file = reasoner.prompts_dir / "summarization_v1.txt"
        assert prompt_file.exists()


class TestExecute:
    """Test execute dispatcher."""

    @pytest.mark.asyncio
    async def test_execute_categorize_action(self, mocker):
        """Test execute with categorize action."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test Article",
            description="Test description for categorization purposes and testing",
            url="https://example.com/test"
        )

        mock_result = CategoryResult(
            category="Artificial Intelligence & Machine Learning > Generative AI & LLMs",
            confidence=0.85,
            reasoning="Tech article about AI"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("categorize", article)

        assert result.success is True
        assert result.data["category"] == "Artificial Intelligence & Machine Learning > Generative AI & LLMs"
        assert result.data["confidence"] == 0.85
        assert result.data["reasoning"] == "Tech article about AI"
        assert result.error is None

    @pytest.mark.asyncio
    async def test_execute_summarize_action(self, mocker):
        """Test execute with summarize action."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test Article",
            description="Test description for article",
            content="Test content that is definitely longer than 50 characters for validation purposes.",
            url="https://example.com/test"
        )

        mock_result = SummaryResult(
            summary="This is a test summary that is definitely longer than 50 characters for validation.",
            word_count=13
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("summarize", article)

        assert result.success is True
        assert result.data["word_count"] == 13
        assert result.error is None

    @pytest.mark.asyncio
    async def test_execute_summarize_updates_article(self, mocker):
        """Test summarization through execute updates article model."""
        reasoner = LLMReasoner()

        article = Article(
            title="Tech Announcement",
            description="Major tech company announces new product",
            content="A major tech company announced a new product today with revolutionary features and capabilities...",
            url="https://example.com/article"
        )

        assert article.summary is None

        mock_result = SummaryResult(
            summary="A leading technology company unveiled its latest innovation, promising significant improvements over previous models.",
            word_count=15
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("summarize", article)

        assert result.success is True
        assert article.summary is not None
        assert len(article.summary) >= 50
        assert article.summary == mock_result.summary

    @pytest.mark.asyncio
    async def test_execute_unknown_action(self):
        """Test execute with unknown action."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test Article",
            description="Test description for article testing",
            url="https://example.com/test"
        )

        result = await reasoner.execute("unknown_action", article)

        assert result.success is False
        assert result.data is None
        assert "Unknown action" in result.error
        assert "unknown_action" in result.error

    @pytest.mark.asyncio
    async def test_execute_with_custom_model(self, mocker):
        """Test execute passes custom model parameter."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test",
            description="Test description for testing purposes",
            url="https://example.com/test"
        )

        mock_result = CategoryResult(
            category="General Business News > General Economic News",
            confidence=0.9,
            reasoning="Test"
        )

        mock_generate = mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        await reasoner.execute("categorize", article, model="llama3.2:1b")

        call_args = mock_generate.call_args
        assert call_args.kwargs['model'] == "llama3.2:1b"

    @pytest.mark.asyncio
    async def test_execute_handles_exceptions(self, mocker):
        """Test execute handles exceptions gracefully."""
        reasoner = LLMReasoner()

        article = Article(
            title="Test",
            description="Test description for testing",
            url="https://example.com/test"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            side_effect=Exception("LLM service unavailable")
        )

        result = await reasoner.execute("categorize", article)

        assert result.success is False
        assert result.data is None
        assert "LLM service unavailable" in result.error


class TestPromptTemplates:
    """Test prompt template loading."""

    def test_categorization_prompt_exists(self):
        """Test categorization prompt file exists."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "categorization_v1.txt"

        assert prompt_file.exists()
        assert prompt_file.is_file()

    def test_categorization_prompt_has_placeholders(self):
        """Test categorization prompt has required placeholders."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "categorization_v1.txt"

        content = prompt_file.read_text()
        assert "{categories}" in content
        assert "{description}" in content

    def test_summarization_prompt_exists(self):
        """Test summarization prompt file exists."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "summarization_v1.txt"

        assert prompt_file.exists()
        assert prompt_file.is_file()

    def test_summarization_prompt_has_placeholders(self):
        """Test summarization prompt has required placeholders."""
        reasoner = LLMReasoner()
        prompt_file = reasoner.prompts_dir / "summarization_v1.txt"

        content = prompt_file.read_text()
        assert "{title}" in content
        assert "{content}" in content

    def test_prompts_directory_structure(self):
        """Test prompts directory has expected structure."""
        reasoner = LLMReasoner()

        categorization = reasoner.prompts_dir / "categorization_v1.txt"
        summarization = reasoner.prompts_dir / "summarization_v1.txt"

        assert categorization.exists()
        assert summarization.exists()


class TestToolInterface:
    """Test BaseTool interface implementation."""

    def test_implements_name_property(self):
        """Test tool implements name property."""
        reasoner = LLMReasoner()

        assert hasattr(reasoner, 'name')
        assert isinstance(reasoner.name, str)
        assert len(reasoner.name) > 0

    def test_implements_description_property(self):
        """Test tool implements description property."""
        reasoner = LLMReasoner()

        assert hasattr(reasoner, 'description')
        assert isinstance(reasoner.description, str)
        assert len(reasoner.description) > 0

    @pytest.mark.asyncio
    async def test_implements_execute_method(self):
        """Test tool implements execute method."""
        reasoner = LLMReasoner()

        assert hasattr(reasoner, 'execute')
        assert callable(reasoner.execute)


class TestIntegration:
    """Integration tests for LLMReasoner."""

    @pytest.mark.asyncio
    async def test_full_categorization_workflow(self, mocker):
        """Test complete categorization workflow."""
        reasoner = LLMReasoner()

        article = Article(
            title="India's UPI transactions hit record high",
            description="Unified Payments Interface processes 10 billion transactions in December setting new record",
            url="https://example.com/upi-record"
        )

        mock_result = CategoryResult(
            category="Fintech & Digital Banking > Digital Payments & UPI",
            confidence=0.96,
            reasoning="Article specifically discusses UPI payment system growth"
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("categorize", article)

        assert result.success is True
        assert "UPI" in result.data["category"]
        assert result.data["confidence"] > 0.9

    @pytest.mark.asyncio
    async def test_full_summarization_workflow(self, mocker):
        """Test complete summarization workflow."""
        reasoner = LLMReasoner()

        article = Article(
            title="AI startup raises funding",
            description="New AI company secures Series A investment",
            content="A promising AI startup focused on generative models has raised $50 million in Series A funding. The company plans to use the funds for research and development of advanced language models and expanding their team...",
            url="https://example.com/ai-funding"
        )

        mock_result = SummaryResult(
            summary="An AI startup specializing in generative models secured $50M in Series A funding to develop advanced language models.",
            word_count=18
        )

        mocker.patch.object(
            reasoner.client,
            'generate_structured',
            return_value=mock_result
        )

        result = await reasoner.execute("summarize", article)

        assert result.success is True
        assert article.summary is not None
        assert "AI startup" in result.data["summary"]
        assert result.data["word_count"] > 0
