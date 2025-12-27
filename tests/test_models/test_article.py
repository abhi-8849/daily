"""
Tests for Article model.

Path: tests/test_models/test_article.py
"""

import pytest
from pydantic import ValidationError

from daily.models.article import Article
from daily.config.settings import settings


class TestArticleValidation:
    """Test Article model validation rules."""

    def test_valid_article_minimal(self):
        """Test article creation with minimal required fields."""
        article = Article(
            title="Test Article",
            content="This is a test article content that is longer than 50 characters.",
            url="https://www.toi.com/stories/newspaper/test-article"
        )

        assert article.title == "Test Article"
        assert len(article.content) >= 50
        assert article.url == "https://www.toi.com/stories/newspaper/test-article"
        assert article.short_desc is None
        assert article.author is None
        assert article.category is None

    def test_valid_article_full(self):
        """Test article creation with all fields."""
        article = Article(
            title="PNB reports 24K cr fraud",
            short_desc="Punjab National Bank discovers major fraud",
            content="Full article content that is definitely longer than 50 characters here.",
            url="https://www.toi.com/stories/newspaper/PNB-REPORTS-24K-CR-FRAUD",
            author="Financial Express Bureau",
            category="Finance",
            summary="PNB discovered a massive fraud scheme in SREI accounts. Summary is longer than 50 chars.",
            confidence=0.95,
            content_hash="a" * 64  # Valid 64-char hex
        )

        assert article.title == "PNB reports 24K cr fraud"
        assert article.short_desc == "Punjab National Bank discovers major fraud"
        assert article.author == "Financial Express Bureau"
        assert article.category == "Finance"
        assert article.confidence == 0.95
        assert len(article.content_hash) == 64

    def test_title_too_short(self):
        """Test title validation fails for short titles."""
        with pytest.raises(ValidationError):
            Article(
                title="Abc",  # 3 chars < min_length=4
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test"
            )

    def test_title_empty_after_strip(self):
        """Test title validation fails for whitespace-only titles."""
        with pytest.raises(ValidationError):
            Article(
                title="   ",  # Whitespace only
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test"
            )

    def test_content_too_short(self):
        """Test content validation fails for short content."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Too short content only 24 characters long.",  # < 50 chars
                url="https://www.toi.com/stories/test"
            )

    def test_category_not_in_allowed_list(self):
        """Test category validation fails for invalid categories."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                category="InvalidCategory"
            )

    def test_valid_category(self):
        """Test category validation passes for allowed categories."""
        for category in settings.article_categories:
            article = Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                category=category
            )
            assert article.category == category

    def test_confidence_out_of_range_low(self):
        """Test confidence validation fails for values < 0."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                confidence=-0.1
            )

    def test_confidence_out_of_range_high(self):
        """Test confidence validation fails for values > 1."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                confidence=1.5
            )

    def test_content_hash_invalid_format(self):
        """Test content_hash validation fails for invalid format."""
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                content_hash="invalid_hash_not_64_hex_chars"
            )

    def test_content_hash_valid_format(self):
        """Test content_hash validation passes for valid SHA256 hash."""
        valid_hash = "a" * 64  # 64 hex characters
        article = Article(
            title="Valid Title",
            content="Content that is definitely longer than 50 characters here.",
            url="https://www.toi.com/stories/test",
            content_hash=valid_hash
        )
        assert article.content_hash == valid_hash

    def test_short_desc_valid(self):
        """Test short_desc validation passes for valid description."""
        article = Article(
            title="Valid Title",
            content="Content that is definitely longer than 50 characters here.",
            url="https://www.toi.com/stories/test",
            short_desc="This is a valid short description under 500 chars"
        )
        assert article.short_desc == "This is a valid short description under 500 chars"

    def test_short_desc_strips_whitespace(self):
        """Test short_desc strips leading/trailing whitespace."""
        article = Article(
            title="Valid Title",
            content="Content that is definitely longer than 50 characters here.",
            url="https://www.toi.com/stories/test",
            short_desc="   Whitespace around   "
        )
        assert article.short_desc == "Whitespace around"

    def test_summary_length_constraints(self):
        """Test summary validation enforces min/max length."""
        # Too short summary
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                summary="Too short"  # < 50 chars
            )

        # Too long summary
        long_summary = "x" * 501
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                summary=long_summary
            )

    def test_author_max_length(self):
        """Test author validation enforces max length."""
        long_author = "x" * 201
        with pytest.raises(ValidationError):
            Article(
                title="Valid Title",
                content="Content that is definitely longer than 50 characters here.",
                url="https://www.toi.com/stories/test",
                author=long_author
            )

    def test_model_dump_excludes_none(self):
        """Test model serialization excludes None values."""
        article = Article(
            title="Test",
            content="Content that is definitely longer than 50 characters here.",
            url="https://www.toi.com/stories/test"
        )

        data = article.model_dump(exclude_none=True)
        assert "short_desc" not in data
        assert "author" not in data
        assert "category" not in data
        assert "date" not in data
        assert "summary" not in data
        assert "confidence" not in data
        assert "content_hash" not in data

    def test_whitespace_stripping(self):
        """Test automatic whitespace stripping."""
        article = Article(
            title="  Test Article  ",
            content="  Content that is definitely longer than 50 characters here.  ",
            url="https://www.toi.com/stories/test",
            author="  John Doe  ",
            short_desc="  Short desc  "
        )

        assert article.title == "Test Article"
        assert article.author == "John Doe"
        assert article.short_desc == "Short desc"
