"""
Tests for PublicationNavigator tool.

Path: tests/test_tools/test_mag_navigator.py
"""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
import pytest

from daily.tools.mag_navigator import (
    PublicationNavigator,
    LoginError,
    ExtractionError,
    NavigatorError
)


class TestNavigatorInitialization:
    """Test PublicationNavigator initialization."""

    def test_default_initialization(self):
        """Test navigator initializes with defaults."""
        navigator = PublicationNavigator()

        assert navigator.name == "publication_navigator"
        assert "Playwright" in navigator.description
        assert navigator.browser is None
        assert navigator.page is None
        assert navigator._authenticated is False

    def test_rate_limiter_initialized(self):
        """Test rate limiter is created."""
        navigator = PublicationNavigator()

        assert navigator.rate_limiter is not None


class TestExecuteMethod:
    """Test execute() dispatcher method."""

    @pytest.mark.asyncio
    async def test_execute_login_action(self, mocker):
        """Test execute with login action."""
        navigator = PublicationNavigator()
        mocker.patch.object(navigator, '_login', AsyncMock(return_value=Mock(success=True, data={"authenticated": True})))

        result = await navigator.execute("login")

        assert result.success is True

    @pytest.mark.asyncio
    async def test_execute_extract_parent_url_action(self, mocker):
        """Test execute with extract_parent_url action."""
        navigator = PublicationNavigator()
        mock_result = Mock(success=True, data={"parent_url": "/stories/..."})
        mocker.patch.object(navigator, '_discover_parent_url', AsyncMock(return_value=mock_result))

        result = await navigator.execute("extract_parent_url", publication_path="/IN/Publisher/")

        assert result.success is True
        assert result.data["parent_url"] == "/stories/..."

    @pytest.mark.asyncio
    async def test_execute_extract_urls_action(self, mocker):
        """Test execute with extract_urls action."""
        navigator = PublicationNavigator()
        mock_result = Mock(
            success=True,
            data={"articles": [{"url": "url1", "description": "desc1"}]}
        )
        mocker.patch.object(
            navigator,
            '_extract_articles_url_and_desc',
            AsyncMock(return_value=mock_result)
        )

        result = await navigator.execute("extract_urls", parent_url="/stories/...")

        assert result.success is True
        assert len(result.data["articles"]) == 1

    @pytest.mark.asyncio
    async def test_execute_cleanup_action(self, mocker):
        """Test execute with cleanup action."""
        navigator = PublicationNavigator()
        mocker.patch.object(navigator, '_cleanup_action', AsyncMock(return_value=Mock(success=True)))

        result = await navigator.execute("cleanup")

        assert result.success is True

    @pytest.mark.asyncio
    async def test_execute_unknown_action(self):
        """Test unknown action handling."""
        navigator = PublicationNavigator()

        result = await navigator.execute("unknown_action")

        assert result.success is False
        assert "Unknown action" in result.error


class TestLogin:
    """Test login functionality."""

    @pytest.mark.asyncio
    async def test_login_reuse_cookies_success(self, mocker):
        """Test login reuses valid cookies."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_page.url = "https://example.com/dashboard"
        mock_page.goto = AsyncMock()
        navigator.page = mock_page
        navigator.browser = Mock()

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=True))
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        result = await navigator._login()

        assert result.success is True
        assert navigator._authenticated is True

    @pytest.mark.asyncio
    async def test_login_fresh_success(self, mocker):
        """Test fresh login success."""
        navigator = PublicationNavigator()

        mock_locator = AsyncMock()
        mock_locator.click = AsyncMock()
        mock_locator.type = AsyncMock()

        mock_page = AsyncMock()
        mock_page.url = "https://example.com/dashboard"
        mock_page.goto = AsyncMock()
        mock_page.wait_for_selector = AsyncMock()
        mock_page.click = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.title = AsyncMock(return_value="Dashboard")
        mock_page.locator = Mock(return_value=mock_locator)

        mock_context = Mock()
        mock_context.storage_state = AsyncMock(return_value={})
        mock_page.context = mock_context

        navigator.page = mock_page
        navigator.browser = Mock()

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))
        mocker.patch.object(navigator, '_save_cookies', AsyncMock())
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        result = await navigator._login()

        assert result.success is True
        assert navigator._authenticated is True

    @pytest.mark.asyncio
    async def test_login_failure_invalid_url(self, mocker):
        """Test login fails due to bad redirect."""
        navigator = PublicationNavigator()

        mock_locator = AsyncMock()
        mock_locator.click = AsyncMock()
        mock_locator.type = AsyncMock()

        mock_page = AsyncMock()
        mock_page.url = "https://example.com/login/email?error=invalid"
        mock_page.goto = AsyncMock()
        mock_page.wait_for_selector = AsyncMock()
        mock_page.click = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)

        mock_context = Mock()
        mock_context.storage_state = AsyncMock(return_value={})
        mock_page.context = mock_context

        navigator.page = mock_page
        navigator.browser = Mock()

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))
        mocker.patch.object(navigator, '_save_cookies', AsyncMock())
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        with pytest.raises(LoginError):
            await navigator._login()


class TestDiscoverParentURL:
    """Test parent URL discovery."""

    @pytest.mark.asyncio
    async def test_discover_parent_url_success(self, mocker):
        """Test successful parent URL extraction."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mock_locator = AsyncMock()
        mock_locator.wait_for = AsyncMock()
        mock_locator.get_attribute = AsyncMock(return_value="/stories/Newspaper/1212/Financial-Express")
        mock_locator.click = AsyncMock()

        mock_keyboard = Mock()
        mock_keyboard.press = AsyncMock()

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)
        mock_page.keyboard = mock_keyboard
        mock_page.evaluate = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.url = "https://example.com/stories/..."

        navigator.page = mock_page
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        result = await navigator._discover_parent_url("/IN/Publisher/Publication/")

        assert result.success is True
        assert result.data["parent_url"] == "/stories/Newspaper/1212/Financial-Express"

    @pytest.mark.asyncio
    async def test_discover_parent_url_missing_auth(self):
        """Test discover fails if not authenticated."""
        navigator = PublicationNavigator()
        navigator._authenticated = False
        navigator.page = AsyncMock()

        result = await navigator._discover_parent_url("/IN/Publisher/")

        assert result.success is False
        assert "Must login first" in result.error


class TestExtractArticlesURLAndDesc:
    """Test article extraction with descriptions."""

    @pytest.mark.asyncio
    async def test_extract_single_page(self, mocker):
        """Test single page extraction."""
        navigator = PublicationNavigator()
        navigator._authenticated = True
        navigator.page = AsyncMock()

        today_articles = [
            {"url": "url1", "description": "desc1"},
            {"url": "url2", "description": "desc2"}
        ]
        mocker.patch.object(
            navigator,
            '_get_today_articles',
            AsyncMock(return_value=(today_articles, False))
        )

        result = await navigator._extract_articles_url_and_desc("/stories/...")

        assert result.success is True
        assert len(result.data["articles"]) == 2

    @pytest.mark.asyncio
    async def test_extract_no_articles(self, mocker):
        """Test no articles found."""
        navigator = PublicationNavigator()
        navigator._authenticated = True
        navigator.page = AsyncMock()

        mocker.patch.object(
            navigator,
            '_get_today_articles',
            AsyncMock(return_value=([], False))
        )

        result = await navigator._extract_articles_url_and_desc("/stories/...")

        assert result.success is True
        assert len(result.data["articles"]) == 0


class TestGetTodayArticles:
    """Test JSON-LD article extraction."""

    @pytest.mark.asyncio
    async def test_get_today_articles_from_jsonld(self, mocker):
        """Test extracting from ItemList JSON-LD."""
        navigator = PublicationNavigator()
        navigator.page = AsyncMock()

        today_str = datetime.now().strftime("%B %d, %Y")
        json_ld = {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "item": {
                        "name": f"Test - {today_str}",
                        "url": "https://example.com/story1",
                        "description": "Test description 1"
                    }
                },
                {
                    "item": {
                        "name": "Old article",
                        "url": "https://example.com/old",
                        "description": "Old desc"
                    }
                }
            ]
        }

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value=json.dumps(json_ld))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        navigator.page.locator = Mock(return_value=mock_scripts)

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is True
        assert len(articles) == 1
        assert articles[0]["url"] == "https://example.com/story1"

    @pytest.mark.asyncio
    async def test_get_today_articles_no_match(self, mocker):
        """Test no today's articles match."""
        navigator = PublicationNavigator()
        navigator.page = AsyncMock()

        today_str = "January 04, 2026"
        json_ld = {"@type": "ItemList", "itemListElement": [{"item": {"name": "December news" }}]}

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value=json.dumps(json_ld))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        navigator.page.locator = Mock(return_value=mock_scripts)

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is False
        assert len(articles) == 0


class TestCleanup:
    """Test cleanup functionality."""

    @pytest.mark.asyncio
    async def test_cleanup_success(self, mocker):
        """Test successful cleanup."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_page.close = AsyncMock()

        mock_browser = AsyncMock()
        mock_browser.close = AsyncMock()

        mock_playwright = AsyncMock()
        mock_playwright.stop = AsyncMock()

        navigator.browser = mock_browser
        navigator.page = mock_page
        navigator.playwright = mock_playwright
        navigator._authenticated = True

        result = await navigator._cleanup_action()

        assert result.success is True
        mock_browser.close.assert_called_once()
        mock_playwright.stop.assert_called_once()
        assert navigator._authenticated is False

    @pytest.mark.asyncio
    async def test_cleanup_partial_failure(self, mocker):
        """Test cleanup handles partial failures."""
        navigator = PublicationNavigator()

        mock_browser = AsyncMock()
        mock_browser.close.side_effect = Exception("Browser close failed")
        navigator.browser = mock_browser
        navigator.page = None
        navigator._authenticated = True

        result = await navigator._cleanup_action()

        assert result.success is True
