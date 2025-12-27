"""
Tests for Newsletter model.

Path: tests/test_models/test_newsletter.py
"""

from datetime import datetime

import pytest
from pydantic import ValidationError

from daily.models.article import Article
from daily.models.newsletter import Newsletter


class TestNewsletterCreation:
    """Test Newsletter initialization."""

    def test_default_initialization(self):
        """Test Newsletter creates with default values."""
        newsletter = Newsletter()

        assert isinstance(newsletter.date, datetime)
        assert newsletter.articles_by_category == {}
        assert newsletter.total_articles == 0
        assert newsletter.failed_articles == 0

    def test_custom_initialization(self):
        """Test Newsletter with custom values."""
        test_date = datetime(2025, 12, 27, 7, 0, 0)
        newsletter = Newsletter(
            date=test_date,
            total_articles=10,
            failed_articles=2
        )

        assert newsletter.date == test_date
        assert newsletter.total_articles == 10
        assert newsletter.failed_articles == 2


class TestArticleGrouping:
    """Test article categorization and grouping."""

    def test_add_article_creates_category(self):
        """Test adding article creates category if not exists."""
        newsletter = Newsletter()
        article = Article(
            title="Test Article",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/test",
            category="Finance"
        )

        newsletter.add_article(article)

        assert "Finance" in newsletter.articles_by_category
        assert len(newsletter.articles_by_category["Finance"]) == 1

    def test_add_article_appends_to_existing_category(self):
        """Test adding article to existing category."""
        newsletter = Newsletter()

        article1 = Article(
            title="Article 1",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/test1",
            category="Finance"
        )
        article2 = Article(
            title="Article 2",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/test2",
            category="Finance"
        )

        newsletter.add_article(article1)
        newsletter.add_article(article2)

        assert len(newsletter.articles_by_category["Finance"]) == 2

    def test_add_article_without_category_fails(self):
        """Test adding article without category raises error."""
        newsletter = Newsletter()
        article = Article(
            title="Test",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/test"
            # No category
        )

        with pytest.raises(ValueError) as exc_info:
            newsletter.add_article(article)

        assert "without category" in str(exc_info.value).lower()

    def test_add_articles_multiple_categories(self):
        """Test adding articles across multiple categories."""
        newsletter = Newsletter()

        finance_article = Article(
            title="Finance Article",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/finance",
            category="Finance"
        )
        sports_article = Article(
            title="Sports Article",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/sports",
            category="Sports"
        )

        newsletter.add_article(finance_article)
        newsletter.add_article(sports_article)

        assert len(newsletter.articles_by_category) == 2
        assert "Finance" in newsletter.articles_by_category
        assert "Sports" in newsletter.articles_by_category


class TestSuccessRate:
    """Test success rate calculations."""

    def test_success_rate_no_articles(self):
        """Test success rate with no articles."""
        newsletter = Newsletter()
        assert newsletter.success_rate == 0.0

    def test_success_rate_all_successful(self):
        """Test success rate with all articles successful."""
        newsletter = Newsletter(
            total_articles=10,
            failed_articles=0
        )
        assert newsletter.success_rate == 1.0

    def test_success_rate_partial_success(self):
        """Test success rate with some failures."""
        newsletter = Newsletter(
            total_articles=10,
            failed_articles=2
        )
        # 8 successful out of 10 = 0.8
        assert newsletter.success_rate == 0.8

    def test_success_rate_all_failed(self):
        """Test success rate with all articles failed."""
        newsletter = Newsletter(
            total_articles=5,
            failed_articles=5
        )
        assert newsletter.success_rate == 0.0


class TestArticleCount:
    """Test article counting."""

    def test_article_count_empty(self):
        """Test article count with no articles."""
        newsletter = Newsletter()
        assert newsletter.article_count == 0

    def test_article_count_single_category(self):
        """Test article count with one category."""
        newsletter = Newsletter()

        for i in range(3):
            article = Article(
                title=f"Article {i}",
                content="Content that is definitely longer than 50 characters here.",
                url=f"https://abcnews.com/test{i}",
                category="Finance"
            )
            newsletter.add_article(article)

        assert newsletter.article_count == 3

    def test_article_count_multiple_categories(self):
        """Test article count across multiple categories."""
        newsletter = Newsletter()

        # Add 2 Finance articles
        for i in range(2):
            newsletter.add_article(Article(
                title=f"Finance {i}",
                content="Content that is definitely longer than 50 characters here.",
                url=f"https://abcnews.com/finance{i}",
                category="Finance"
            ))

        # Add 3 Sports articles
        for i in range(3):
            newsletter.add_article(Article(
                title=f"Sports {i}",
                content="Content that is definitely longer than 50 characters here.",
                url=f"https://abcnews.com/sports{i}",
                category="Sports"
            ))

        assert newsletter.article_count == 5


class TestValidation:
    """Test newsletter validation rules."""

    def test_invalid_category_in_articles_by_category(self):
        """Test validation fails for invalid categories."""
        with pytest.raises(ValidationError) as exc_info:
            Newsletter(
                articles_by_category={
                    "InvalidCategory": []
                }
            )

        errors = exc_info.value.errors()
        assert any("invalid category" in str(e).lower() for e in errors)

    def test_valid_categories_accepted(self):
        """Test validation passes for valid categories."""
        newsletter = Newsletter(
            articles_by_category={
                "Finance": [],
                "Politics": [],
                "Sports": []
            }
        )

        assert "Finance" in newsletter.articles_by_category
        assert "Politics" in newsletter.articles_by_category
        assert "Sports" in newsletter.articles_by_category

    def test_failed_articles_non_negative(self):
        """Test failed_articles cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            Newsletter(failed_articles=-1)

        errors = exc_info.value.errors()
        assert any("greater than or equal to 0" in str(e).lower() for e in errors)

    def test_total_articles_non_negative(self):
        """Test total_articles cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            Newsletter(total_articles=-1)

        errors = exc_info.value.errors()
        assert any("greater than or equal to 0" in str(e).lower() for e in errors)


class TestSerialization:
    """Test newsletter serialization."""

    def test_model_dump_excludes_empty_categories(self):
        """Test serialization of empty categories."""
        newsletter = Newsletter(
            articles_by_category={}
        )

        data = newsletter.model_dump()
        assert data["articles_by_category"] == {}

    def test_model_dump_with_articles(self):
        """Test serialization with articles."""
        newsletter = Newsletter()
        article = Article(
            title="Test",
            content="Content that is definitely longer than 50 characters here.",
            url="https://abcnews.com/test",
            category="Finance"
        )
        newsletter.add_article(article)

        data = newsletter.model_dump()

        assert "Finance" in data["articles_by_category"]
        assert len(data["articles_by_category"]["Finance"]) == 1
        assert data["articles_by_category"]["Finance"][0]["title"] == "Test"
