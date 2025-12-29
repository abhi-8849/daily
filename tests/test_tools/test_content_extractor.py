"""
Tests for ContentExtractor tool.

Path: tests/test_tools/test_content_extractor.py
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
import httpx

from daily.tools.content_extractor import ContentExtractor
from daily.models.article import Article


class TestContentExtractorInitialization:
    """Test ContentExtractor initialization."""

    def test_default_initialization(self):
        """Test extractor initializes with defaults."""
        extractor = ContentExtractor()

        assert extractor.name == "content_extractor"
        assert "trafilatura" in extractor.description
        assert extractor.rate_limiter is not None
        assert extractor.client is None  # Not initialized until cookies set
        assert extractor.parser is not None

    def test_set_cookies(self):
        """Test setting authentication cookies."""
        extractor = ContentExtractor()

        cookies = [
            {"name": "session", "value": "abc123"},
            {"name": "user_id", "value": "456"}
        ]

        extractor.set_cookies(cookies)

        assert extractor._cookies == cookies
        assert extractor.client is not None


class TestExecute:
    """Test article extraction."""

    @pytest.mark.asyncio
    async def test_execute_success(self, mocker):
        """Test successful article extraction."""
        extractor = ContentExtractor()

        # Mock HTTP response
        mock_response = Mock()
        mock_response.text = "<html><h1>Test Title</h1><p>Content here that is longer than 50 characters.</p></html>"
        mock_response.raise_for_status = Mock()

        # Mock client
        mock_client = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)
        extractor.client = mock_client

        # Mock parser
        mocker.patch.object(
            extractor.parser,
            'extract_article_content',
            return_value={
                "title": "Test Article",
                "short_desc": "Short description",
                "author": "John Doe",
                "content": "Full article content that is definitely longer than 50 characters here."
            }
        )

        # Mock rate limiter
        mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

        # Execute
        result = await extractor.execute("https://example.com/article")

        assert result.success is True
        assert isinstance(result.data, Article)
        assert result.data.title == "Test Article"
        assert result.data.author == "John Doe"

    @pytest.mark.asyncio
    async def test_execute_no_title(self, mocker):
        """Test extraction fails when no title found."""
        extractor = ContentExtractor()

        # Mock HTTP response
        mock_response = Mock()
        mock_response.text = "<html><p>Content only</p></html>"
        mock_response.raise_for_status = Mock()

        mock_client = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)
        extractor.client = mock_client

        # Mock parser (no title)
        mocker.patch.object(
            extractor.parser,
            'extract_article_content',
            return_value={
                "title": None,
                "short_desc": None,
                "author": None,
                "content": "Some content"
            }
        )

        mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

        # Execute
        result = await extractor.execute("https://example.com/article")

        assert result.success is False
        assert "Could not extract title" in result.error

    @pytest.mark.asyncio
    async def test_execute_no_content(self, mocker):
        """Test extraction fails when no content found."""
        extractor = ContentExtractor()

        # Mock HTTP response
        mock_response = Mock()
        mock_response.text = "<html><h1>Title</h1></html>"
        mock_response.raise_for_status = Mock()

        mock_client = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)
        extractor.client = mock_client

        # Mock parser (no content)
        mocker.patch.object(
            extractor.parser,
            'extract_article_content',
            return_value={
                "title": "Test Article",
                "short_desc": None,
                "author": None,
                "content": None
            }
        )

        mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

        # Execute
        result = await extractor.execute("https://example.com/article")

        assert result.success is False
        assert "Could not extract content" in result.error

    @pytest.mark.asyncio
    async def test_execute_http_timeout(self, mocker):
        """Test extraction handles timeout."""
        extractor = ContentExtractor()

        # Mock timeout
        mock_client = Mock()
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("Timeout"))
        extractor.client = mock_client

        mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

        # Execute
        result = await extractor.execute("https://example.com/article")

        assert result.success is False
        assert "timeout" in result.error.lower()

    @pytest.mark.asyncio
    async def test_execute_http_error(self, mocker):
        """Test extraction handles HTTP errors."""
        extractor = ContentExtractor()

        # Mock 404 error
        mock_response = Mock()
        mock_response.status_code = 404

        mock_client = Mock()
        mock_client.get = AsyncMock(
            side_effect=httpx.HTTPStatusError("Not Found", request=Mock(), response=mock_response)
        )
        extractor.client = mock_client

        mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

        # Execute
        result = await extractor.execute("https://example.com/article")

        assert result.success is False
        assert "404" in result.error

    @pytest.mark.asyncio
    async def test_execute_initializes_client_without_cookies(self, mocker):
        """Test client is initialized without cookies if none set."""
        extractor = ContentExtractor()
        assert extractor.client is None

        # Mock HTTP response
        mock_response = Mock()
        mock_response.text = "<html><h1>Title</h1><p>Content longer than 50 chars.</p></html>"
        mock_response.raise_for_status = Mock()

        # Mock httpx.AsyncClient initialization
        mock_client = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch('daily.tools.content_extractor.httpx.AsyncClient', return_value=mock_client):
            mocker.patch.object(
                extractor.parser,
                'extract_article_content',
                return_value={
                    "title": "Test",
                    "short_desc": None,
                    "author": None,
                    "content": "Content longer than 50 chars here."
                }
            )
            mocker.patch.object(extractor.rate_limiter, 'wait', AsyncMock())

            result = await extractor.execute("https://example.com/article")

            assert result.success is False
            assert extractor.client is not None

    @pytest.mark.asyncio
    async def test_execute_rate_limited(self, mocker):
        """Test rate limiter is called."""
        extractor = ContentExtractor()

        # Mock successful response
        mock_response = Mock()
        mock_response.text = "<html><h1>Title</h1><p>Content longer than 50 chars here.</p></html>"
        mock_response.raise_for_status = Mock()

        mock_client = Mock()
        mock_client.get = AsyncMock(return_value=mock_response)
        extractor.client = mock_client

        mocker.patch.object(
            extractor.parser,
            'extract_article_content',
            return_value={
                "title": "Test",
                "short_desc": None,
                "author": None,
                "content": "Content longer than 50 characters here for testing."
            }
        )

        # Mock rate limiter
        mock_wait = AsyncMock()
        mocker.patch.object(extractor.rate_limiter, 'wait', mock_wait)

        # Execute
        await extractor.execute("https://example.com/article")

        # Verify rate limiter called
        mock_wait.assert_called_once()
