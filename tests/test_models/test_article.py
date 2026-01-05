"""
Tests for Article model.

Path: tests/test_models/test_article.py
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from daily.models.article import Article


class TestArticleValidation:
    """Test Article model validation rules."""

    def test_valid_article_minimal(self):
        """Test article creation with minimal required fields."""
        article = Article(
            title="Test Article",
            description="This is a test article description that is longer than 10 characters.",
            url="https://example.com/test-article"
        )

        assert article.title == "Test Article"
        assert article.description == "This is a test article description that is longer than 10 characters."
        assert article.url == "https://example.com/test-article"
        assert article.content is None
        assert article.short_desc is None
        assert article.author is None
        assert article.category is None

    def test_valid_article_full(self):
        """Test article creation with all fields."""
        article = Article(
            title="OpenAI launches GPT-5",
            short_desc="Major AI breakthrough announced",
            description="OpenAI announces GPT-5 with advanced reasoning capabilities...",
            content="Full article text that is definitely longer than 50 characters here.",
            url="https://example.com/article",
            date=datetime(2026, 1, 5),
            author="Jane Smith",
            category="Artificial Intelligence & Machine Learning",
            subcategory="Generative AI & LLMs",
            category_reason="Article discusses ChatGPT and language model advancements",
            summary="OpenAI released GPT-5 with advanced capabilities. This is longer than 50 chars.",
            confidence=0.95,
            content_hash="a" * 64
        )

        assert article.title == "OpenAI launches GPT-5"
        assert article.short_desc == "Major AI breakthrough announced"
        assert article.category == "Artificial Intelligence & Machine Learning"
        assert article.subcategory == "Generative AI & LLMs"
        assert article.category_reason == "Article discusses ChatGPT and language model advancements"
        assert article.confidence == 0.95
        assert len(article.content_hash) == 64

    def test_valid_article_without_content(self):
        """Test article creation without content (as from navigator)."""
        article = Article(
            title="Test Article",
            description="Article description for categorization that is long enough here.",
            url="https://example.com/article"
        )

        assert article.content is None
        assert article.description is not None

    def test_title_too_short(self):
        """Test title validation fails for short titles."""
        with pytest.raises(ValidationError):
            Article(
                title="Abc",  # 3 chars < min_length=4
                description="Valid description that is longer than 10 characters.",
                url="https://example.com/test"
            )

    def test_title_empty_after_strip(self):
        """Test title validation fails for whitespace-only titles."""
        with pytest.raises(ValidationError):
            Article(
                title="   ",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test"
            )

    def test_description_too_short(self):
        """Test description validation fails for short descriptions."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Short",  # < 10 chars
                url="https://example.com/test"
            )

    def test_content_optional(self):
        """Test content is optional and can be None."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters here.",
            url="https://example.com/test",
            content=None
        )

        assert article.content is None

    def test_content_too_short_when_provided(self):
        """Test content validation fails when provided but too short."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                content="Short content"  # < 50 chars
            )

    def test_content_valid_when_long_enough(self):
        """Test content validation passes when >= 50 chars."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            content="This is valid content that is definitely longer than 50 characters."
        )

        assert article.content is not None
        assert len(article.content) >= 50

    def test_category_not_in_allowed_list(self):
        """Test category validation fails for invalid categories."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                category="InvalidCategory"
            )

    def test_category_valid_investment(self):
        """Test category validation passes for investment categories."""
        from daily.config.categories import INVESTMENT_CATEGORIES

        for category in INVESTMENT_CATEGORIES.keys():
            article = Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                category=category
            )
            assert article.category == category

    def test_category_valid_general(self):
        """Test category validation passes for general categories."""
        from daily.config.categories import GENERAL_CATEGORIES

        for category in GENERAL_CATEGORIES.keys():
            article = Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                category=category
            )
            assert article.category == category

    def test_subcategory_not_in_allowed_list(self):
        """Test subcategory validation fails for invalid subcategories."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                subcategory="InvalidSubcategory"
            )

    def test_subcategory_valid_investment(self):
        """Test subcategory validation passes for investment subcategories."""
        from daily.config.categories import INVESTMENT_CATEGORIES

        # Test first subcategory from each main category
        for main_cat, subcats in INVESTMENT_CATEGORIES.items():
            if subcats:
                article = Article(
                    title="Valid Title",
                    description="Valid description longer than 10 characters.",
                    url="https://example.com/test",
                    category=main_cat,
                    subcategory=subcats[0]
                )
                assert article.subcategory == subcats[0]

    def test_subcategory_valid_general(self):
        """Test subcategory validation passes for general subcategories."""
        from daily.config.categories import GENERAL_CATEGORIES

        # Test first subcategory from each main category
        for main_cat, subcats in GENERAL_CATEGORIES.items():
            if subcats:
                article = Article(
                    title="Valid Title",
                    description="Valid description longer than 10 characters.",
                    url="https://example.com/test",
                    category=main_cat,
                    subcategory=subcats[0]
                )
                assert article.subcategory == subcats[0]

    def test_category_reason_optional(self):
        """Test category_reason is optional."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test"
        )

        assert article.category_reason is None

    def test_category_reason_valid(self):
        """Test category_reason can be set."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            category_reason="Article discusses AI technology"
        )

        assert article.category_reason == "Article discusses AI technology"

    def test_confidence_out_of_range_low(self):
        """Test confidence validation fails for values < 0."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                confidence=-0.1
            )

    def test_confidence_out_of_range_high(self):
        """Test confidence validation fails for values > 1."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                confidence=1.5
            )

    def test_confidence_valid_range(self):
        """Test confidence validation passes for valid range [0, 1]."""
        article1 = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            confidence=0.0
        )
        assert article1.confidence == 0.0

        article2 = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            confidence=1.0
        )
        assert article2.confidence == 1.0

        article3 = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            confidence=0.75
        )
        assert article3.confidence == 0.75

    def test_content_hash_invalid_format(self):
        """Test content_hash validation fails for invalid format."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                content_hash="invalid_hash"
            )

    def test_content_hash_valid_format(self):
        """Test content_hash validation passes for valid SHA256 hash."""
        valid_hash = "a1b2c3d4" * 8  # 64 hex characters
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            content_hash=valid_hash
        )
        assert article.content_hash == valid_hash

    def test_short_desc_valid(self):
        """Test short_desc validation passes for valid description."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            short_desc="This is a valid short description"
        )
        assert article.short_desc == "This is a valid short description"

    def test_short_desc_strips_whitespace(self):
        """Test short_desc strips leading/trailing whitespace."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            short_desc="   Whitespace around   "
        )
        assert article.short_desc == "Whitespace around"

    def test_summary_length_constraints(self):
        """Test summary validation enforces min/max length."""
        # Too short summary
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                summary="Too short"  # < 50 chars
            )

        # Valid summary
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            summary="This is a valid summary that is definitely longer than 50 characters required."
        )
        assert len(article.summary) >= 50

        # Too long summary
        long_summary = "x" * 3501
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                summary=long_summary
            )

    def test_author_max_length(self):
        """Test author validation enforces max length."""
        long_author = "x" * 201
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                description="Valid description longer than 10 characters.",
                url="https://example.com/test",
                author=long_author
            )

    def test_author_valid(self):
        """Test author field works correctly."""
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            author="Jane Smith"
        )
        assert article.author == "Jane Smith"

    def test_date_field(self):
        """Test date field works correctly."""
        test_date = datetime(2026, 1, 5, 10, 30)
        article = Article(
            title="Valid Title",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test",
            date=test_date
        )
        assert article.date == test_date

    def test_model_dump_excludes_none(self):
        """Test model serialization excludes None values."""
        article = Article(
            title="Test",
            description="Valid description longer than 10 characters.",
            url="https://example.com/test"
        )

        data = article.model_dump(exclude_none=True)
        assert "short_desc" not in data
        assert "content" not in data
        assert "author" not in data
        assert "category" not in data
        assert "subcategory" not in data
        assert "category_reason" not in data
        assert "date" not in data
        assert "summary" not in data
        assert "confidence" not in data
        assert "content_hash" not in data

    def test_whitespace_stripping(self):
        """Test automatic whitespace stripping."""
        article = Article(
            title="  Test Article  ",
            description="  Valid description longer than 10 characters.  ",
            url="https://example.com/test",
            author="  John Doe  ",
            short_desc="  Short desc  "
        )

        assert article.title == "Test Article"
        assert article.description == "Valid description longer than 10 characters."
        assert article.author == "John Doe"
        assert article.short_desc == "Short desc"

    def test_complete_categorized_article(self):
        """Test complete article as it would be after Step 4."""
        article = Article(
            title="AI breakthrough in healthcare",
            description="New AI system diagnoses diseases with 95% accuracy.",
            url="https://example.com/ai-healthcare",
            category="Artificial Intelligence & Machine Learning",
            subcategory="AI in Healthcare & Drug Discovery",
            category_reason="Article discusses AI application in medical diagnosis",
            confidence=0.95
        )

        assert article.category == "Artificial Intelligence & Machine Learning"
        assert article.subcategory == "AI in Healthcare & Drug Discovery"
        assert article.category_reason is not None
        assert article.confidence == 0.95
        assert article.content is None  # Not extracted yet
