"""
Tests for ContentDeduplicator tool.

Path: tests/test_tools/test_content_deduplicator.py
"""

import pytest
from unittest.mock import Mock

from daily.models.article import Article
from daily.tools.content_deduplicator import ContentDeduplicator, TOP_STOPWORDS


class TestDeduplicatorInitialization:
    """Test ContentDeduplicator initialization."""

    def test_default_initialization(self):
        """Test deduplicator initializes correctly."""
        dedup = ContentDeduplicator()

        assert dedup.name == "content_deduplicator"
        assert len(dedup._semantic_fps) == 0
        assert len(dedup._keyword_fps) == 0
        assert dedup._stats == {}

    def test_get_stats_empty(self):
        """Test stats returns correct empty state."""
        dedup = ContentDeduplicator()
        stats = dedup.get_stats()

        assert stats["total_unique"] == 0
        assert stats["duplicate_rate"] == 0.0


class TestFingerprintMethods:
    """Test fingerprint calculation methods."""

    @pytest.fixture
    def sample_article(self):
        """Sample article with URL."""
        return Article(
            title="SEIIA reconstituted for Haryana projects",
            content="The SEIIA committee was reconstituted for Haryana mining projects with new members.",
            url="https://news.example.com/seiia-haryana"
        )

    def test_semantic_fingerprint_consistent(self, sample_article):
        """Test semantic fingerprint is consistent."""
        fp1 = ContentDeduplicator._semantic_fingerprint(sample_article)
        fp2 = ContentDeduplicator._semantic_fingerprint(sample_article)

        assert fp1 == fp2
        assert len(fp1) == 64  # SHA256 hex

    def test_keyword_fingerprint_consistent(self, sample_article):
        """Test keyword fingerprint is consistent."""
        fp1 = ContentDeduplicator._keyword_fingerprint(sample_article)
        fp2 = ContentDeduplicator._keyword_fingerprint(sample_article)

        assert fp1 == fp2
        assert "seiia" in fp1  # Top keyword

    def test_top_keywords_filters_stopwords(self):
        """Test stopwords are filtered correctly."""
        text = "the seiia was reconstituted for haryana projects and was new"
        keywords = ContentDeduplicator._get_top_keywords(text, 5)

        assert "seiia" in keywords
        assert "haryana" in keywords
        assert "the" not in keywords
        assert "was" not in keywords
        assert "for" not in keywords


class TestExecute:
    """Test execute method behavior."""

    @pytest.fixture
    def unique_articles(self):
        """Articles for testing with URLs."""
        return [
            Article(
                title="SEIAA News",
                content="SEIAA reconstituted Haryana committee projects",
                url="https://news1.com/seiia"
            ),
            Article(
                title="Mining Update",
                content="Haryana mining approvals SEIAA committee",
                url="https://news2.com/mining"
            ),
            Article(
                title="Environment News",
                content="Environmental clearances Haryana projects",
                url="https://news3.com/env"
            )
        ]

    def test_first_article_unique(self):
        """Test first article is marked unique."""
        dedup = ContentDeduplicator()
        article = Article(
            title="First",
            content="The quick brown fox jumps over the lazy dog, cat, sloth",
            url="https://example.com/first"
        )

        result = dedup.execute(article)

        assert result.success is True
        assert result.data["is_duplicate"] is False
        assert result.data["reason"] == "unique"
        assert article.content_hash is not None
        assert len(dedup._semantic_fps) == 1

    def test_semantic_duplicate_detected(self):
        """Test semantic duplicate - identical everything."""
        dedup = ContentDeduplicator()
        content = "SEIAA reconstituted Haryana committee projects mining"

        # IDENTICAL title + content = GUARANTEED same fingerprint
        article1 = Article(title="SEIAA News", content=content, url="https://site1.com")
        article2 = Article(title="SEIAA News", content=content, url="https://site2.com")

        result1 = dedup.execute(article1)
        assert result1.success is True
        assert not result1.data["is_duplicate"]

        result2 = dedup.execute(article2)
        assert result2.success is True
        assert result2.data["is_duplicate"] is True  # ✅ 100% Guaranteed!

