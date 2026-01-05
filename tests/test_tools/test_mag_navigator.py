"""
Tests for PublicationNavigator tool.

Path: tests/test_tools/test_mag_navigator.py
"""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch, MagicMock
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
        assert hasattr(navigator.rate_limiter, 'wait')


class TestExecuteMethod:
    """Test execute() dispatcher method."""

    @pytest.mark.asyncio
    async def test_execute_login_action(self, mocker):
        """Test execute with login action."""
        navigator = PublicationNavigator()
        mock_result = Mock(success=True, data={"authenticated": True}, error=None)
        mocker.patch.object(navigator, '_login', AsyncMock(return_value=mock_result))

        result = await navigator.execute("login")

        assert result.success is True
        assert result.data["authenticated"] is True

    @pytest.mark.asyncio
    async def test_execute_extract_parent_url_action(self, mocker):
        """Test execute with extract_parent_url action."""
        navigator = PublicationNavigator()
        mock_result = Mock(success=True, data={"parent_url": "/stories/..."}, error=None)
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
            data={"articles": [{"url": "url1", "description": "desc1"}]},
            error=None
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
        mock_result = Mock(success=True, data={"cleaned_up": True}, error=None)
        mocker.patch.object(navigator, '_cleanup_action', AsyncMock(return_value=mock_result))

        result = await navigator.execute("cleanup")

        assert result.success is True

    @pytest.mark.asyncio
    async def test_execute_unknown_action(self):
        """Test unknown action handling."""
        navigator = PublicationNavigator()

        result = await navigator.execute("unknown_action")

        assert result.success is False
        assert "Unknown action" in result.error
        assert "unknown_action" in result.error

    @pytest.mark.asyncio
    async def test_execute_handles_exception(self, mocker):
        """Test execute handles exceptions gracefully."""
        navigator = PublicationNavigator()
        mocker.patch.object(
            navigator,
            '_login',
            AsyncMock(side_effect=Exception("Test exception"))
        )

        result = await navigator.execute("login")

        assert result.success is False
        assert "Test exception" in result.error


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
        assert result.data["authenticated"] is True
        assert navigator._authenticated is True

    @pytest.mark.asyncio
    async def test_login_reuse_cookies_expired(self, mocker):
        """Test login handles expired cookies."""
        navigator = PublicationNavigator()

        mock_locator = AsyncMock()
        mock_locator.click = AsyncMock()
        mock_locator.type = AsyncMock()

        mock_page = AsyncMock()
        # First goto shows login page (cookies expired)
        mock_page.url = "https://example.com/login/email"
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

        # Simulate: cookies exist but expired (login in URL)
        load_cookies_call_count = 0
        async def load_cookies_side_effect():
            nonlocal load_cookies_call_count
            load_cookies_call_count += 1
            return True if load_cookies_call_count == 1 else False

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(side_effect=load_cookies_side_effect))
        mocker.patch.object(navigator, '_save_cookies', AsyncMock())
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())
        mocker.patch('asyncio.sleep', AsyncMock())

        # After fresh login, change URL to success
        async def goto_side_effect(url, **kwargs):
            if "login/email" in url:
                mock_page.url = "https://example.com/dashboard"
        mock_page.goto.side_effect = goto_side_effect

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
        mocker.patch('asyncio.sleep', AsyncMock())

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
        mocker.patch('asyncio.sleep', AsyncMock())

        with pytest.raises(LoginError, match="Login failed"):
            await navigator._login()

    @pytest.mark.asyncio
    async def test_login_timeout_error(self, mocker):
        """Test login handles timeout."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_page.wait_for_selector = AsyncMock(
            side_effect=Exception("Timeout")
        )
        navigator.page = mock_page
        navigator.browser = Mock()

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        with pytest.raises(LoginError):
            await navigator._login()

    @pytest.mark.asyncio
    async def test_login_no_page_initialized(self, mocker):
        """Test login fails if page is None."""
        navigator = PublicationNavigator()
        navigator.page = None
        navigator.browser = None

        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        with pytest.raises(LoginError, match="Browser page not initialized"):
            await navigator._login()


class TestEnsureBrowser:
    """Test browser initialization."""

    @pytest.mark.asyncio
    async def test_ensure_browser_initializes_new(self, mocker):
        """Test browser initialization from scratch."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)

        mock_browser = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        mock_chromium = Mock()
        mock_chromium.launch = AsyncMock(return_value=mock_browser)

        mock_playwright = Mock()
        mock_playwright.chromium = mock_chromium

        mock_async_playwright = Mock()
        mock_async_playwright.start = AsyncMock(return_value=mock_playwright)

        mocker.patch('daily.tools.mag_navigator.async_playwright', return_value=mock_async_playwright)
        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))

        await navigator._ensure_browser()

        assert navigator.browser is not None
        assert navigator.page is not None

    @pytest.mark.asyncio
    async def test_ensure_browser_with_existing_cookies(self, mocker):
        """Test browser initialization with cookies."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)

        mock_browser = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        mock_chromium = Mock()
        mock_chromium.launch = AsyncMock(return_value=mock_browser)

        mock_playwright = Mock()
        mock_playwright.chromium = mock_chromium

        mock_async_playwright = Mock()
        mock_async_playwright.start = AsyncMock(return_value=mock_playwright)

        mocker.patch('daily.tools.mag_navigator.async_playwright', return_value=mock_async_playwright)
        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=True))

        await navigator._ensure_browser()

        assert navigator.browser is not None
        assert navigator.page is not None

    @pytest.mark.asyncio
    async def test_ensure_browser_already_initialized(self):
        """Test ensure_browser skips if already initialized."""
        navigator = PublicationNavigator()
        navigator.browser = Mock()
        navigator.page = Mock()

        original_browser = navigator.browser
        original_page = navigator.page

        await navigator._ensure_browser()

        assert navigator.browser is original_browser
        assert navigator.page is original_page


class TestCookieManagement:
    """Test cookie loading and saving."""

    @pytest.mark.asyncio
    async def test_load_cookies_exists(self, mocker):
        """Test loading existing cookies."""
        navigator = PublicationNavigator()

        mock_file = Mock()
        mock_file.exists = Mock(return_value=True)

        mocker.patch('daily.tools.mag_navigator.settings.playwright_cookies_file', mock_file)

        result = await navigator._load_cookies()

        assert result is True

    @pytest.mark.asyncio
    async def test_load_cookies_not_exists(self, mocker):
        """Test loading when no cookies exist."""
        navigator = PublicationNavigator()

        mock_file = Mock()
        mock_file.exists = Mock(return_value=False)

        mocker.patch('daily.tools.mag_navigator.settings.playwright_cookies_file', mock_file)

        result = await navigator._load_cookies()

        assert result is False

    @pytest.mark.asyncio
    async def test_save_cookies_success(self, mocker):
        """Test saving cookies to disk."""
        navigator = PublicationNavigator()

        mock_context = AsyncMock()
        mock_context.storage_state = AsyncMock(return_value={"cookies": []})

        mock_page = AsyncMock()
        mock_page.context = mock_context

        navigator.page = mock_page

        mock_file = Mock()
        mock_file.parent.mkdir = Mock()
        mock_file.write_text = Mock()

        mocker.patch('daily.tools.mag_navigator.settings.playwright_cookies_file', mock_file)

        await navigator._save_cookies()

        mock_file.write_text.assert_called_once()

    @pytest.mark.asyncio
    async def test_save_cookies_no_page(self):
        """Test save_cookies returns early if no page."""
        navigator = PublicationNavigator()
        navigator.page = None

        # Should not raise exception
        await navigator._save_cookies()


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
        mocker.patch('asyncio.sleep', AsyncMock())

        result = await navigator._discover_parent_url("/IN/Publisher/Publication/")

        assert result.success is True
        assert result.data["parent_url"] == "/stories/Newspaper/1212/Financial-Express"

    @pytest.mark.asyncio
    async def test_discover_parent_url_missing_path(self):
        """Test discover fails if no publication_path."""
        navigator = PublicationNavigator()

        result = await navigator._discover_parent_url(None)

        assert result.success is False
        assert "publication_path required" in result.error

    @pytest.mark.asyncio
    async def test_discover_parent_url_missing_auth(self):
        """Test discover fails if not authenticated."""
        navigator = PublicationNavigator()
        navigator._authenticated = False
        navigator.page = AsyncMock()

        result = await navigator._discover_parent_url("/IN/Publisher/")

        assert result.success is False
        assert "Must login first" in result.error

    @pytest.mark.asyncio
    async def test_discover_parent_url_no_page(self):
        """Test discover fails if page is None."""
        navigator = PublicationNavigator()
        navigator._authenticated = True
        navigator.page = None

        result = await navigator._discover_parent_url("/IN/Publisher/")

        assert result.success is False
        assert "Browser/page not initialized" in result.error

    @pytest.mark.asyncio
    async def test_discover_parent_url_no_href(self, mocker):
        """Test discover fails if link has no href."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mock_locator = AsyncMock()
        mock_locator.wait_for = AsyncMock()
        mock_locator.get_attribute = AsyncMock(return_value=None)

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)
        mock_page.keyboard = Mock()
        mock_page.keyboard.press = AsyncMock()
        mock_page.evaluate = AsyncMock()

        navigator.page = mock_page
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch('asyncio.sleep', AsyncMock())

        result = await navigator._discover_parent_url("/IN/Publisher/")

        assert result.success is False
        assert "no href attribute" in result.error

    @pytest.mark.asyncio
    async def test_discover_parent_url_timeout(self, mocker):
        """Test discover handles timeout."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        from playwright.async_api import TimeoutError as PlaywrightTimeout

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=PlaywrightTimeout("Timeout"))

        navigator.page = mock_page
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        result = await navigator._discover_parent_url("/IN/Publisher/")

        assert result.success is False
        assert "Timeout" in result.error


class TestExtractArticlesURLAndDesc:
    """Test article extraction with descriptions."""

    @pytest.mark.asyncio
    async def test_extract_single_page(self, mocker):
        """Test single page extraction."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mock_locator = Mock()
        mock_locator.count = AsyncMock(return_value=0)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)
        navigator.page = mock_page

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
    async def test_extract_multiple_pages(self, mocker):
        """Test multiple page extraction with pagination."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        # First page has articles, second page empty
        call_count = 0
        async def get_today_side_effect(today_str):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return ([{"url": "url1", "description": "desc1"}], True)
            else:
                return ([], False)

        mocker.patch.object(
            navigator,
            '_get_today_articles',
            AsyncMock(side_effect=get_today_side_effect)
        )

        mock_next_btn = Mock()
        mock_next_btn.count = AsyncMock(side_effect=[1, 0])
        mock_next_btn.click = AsyncMock()

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_next_btn)
        mock_page.wait_for_load_state = AsyncMock()
        navigator.page = mock_page

        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())
        mocker.patch('asyncio.sleep', AsyncMock())

        result = await navigator._extract_articles_url_and_desc("/stories/...")

        assert result.success is True
        assert len(result.data["articles"]) == 1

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

    @pytest.mark.asyncio
    async def test_extract_missing_parent_url(self):
        """Test extract fails if no parent_url."""
        navigator = PublicationNavigator()

        result = await navigator._extract_articles_url_and_desc(None)

        assert result.success is False
        assert "parent_url required" in result.error

    @pytest.mark.asyncio
    async def test_extract_missing_auth(self):
        """Test extract fails if not authenticated."""
        navigator = PublicationNavigator()
        navigator._authenticated = False

        result = await navigator._extract_articles_url_and_desc("/stories/...")

        assert result.success is False
        assert "Must login first" in result.error

    @pytest.mark.asyncio
    async def test_extract_no_page(self):
        """Test extract fails if page is None."""
        navigator = PublicationNavigator()
        navigator._authenticated = True
        navigator.page = None

        result = await navigator._extract_articles_url_and_desc("/stories/...")

        assert result.success is False
        assert "Browser/page not initialized" in result.error


class TestGetTodayArticles:
    """Test JSON-LD article extraction."""

    @pytest.mark.asyncio
    async def test_get_today_articles_from_jsonld(self):
        """Test extracting from ItemList JSON-LD."""
        navigator = PublicationNavigator()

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

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)
        navigator.page = mock_page

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is True
        assert len(articles) == 1
        assert articles[0]["url"] == "https://example.com/story1"
        assert articles[0]["description"] == "Test description 1"

    @pytest.mark.asyncio
    async def test_get_today_articles_no_match(self):
        """Test no today's articles match."""
        navigator = PublicationNavigator()

        today_str = "January 04, 2026"
        json_ld = {
            "@type": "ItemList",
            "itemListElement": [
                {"item": {"name": "December news"}}
            ]
        }

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value=json.dumps(json_ld))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)
        navigator.page = mock_page

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is False
        assert len(articles) == 0

    @pytest.mark.asyncio
    async def test_get_today_articles_missing_url_or_desc(self):
        """Test articles without URL or description are skipped."""
        navigator = PublicationNavigator()

        today_str = datetime.now().strftime("%B %d, %Y")
        json_ld = {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "item": {
                        "name": f"Test - {today_str}",
                        "url": "https://example.com/story1",
                        # Missing description
                    }
                },
                {
                    "item": {
                        "name": f"Test2 - {today_str}",
                        # Missing url
                        "description": "Test desc"
                    }
                }
            ]
        }

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value=json.dumps(json_ld))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)
        navigator.page = mock_page

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is True
        assert len(articles) == 0  # Both skipped

    @pytest.mark.asyncio
    async def test_get_today_articles_invalid_json(self):
        """Test handles invalid JSON gracefully."""
        navigator = PublicationNavigator()

        today_str = "January 05, 2026"

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value="invalid json{")

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)
        navigator.page = mock_page

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is False
        assert len(articles) == 0

    @pytest.mark.asyncio
    async def test_get_today_articles_no_page(self):
        """Test returns empty if page is None."""
        navigator = PublicationNavigator()
        navigator.page = None

        articles, has_today = await navigator._get_today_articles("January 05, 2026")

        assert has_today is False
        assert len(articles) == 0

    @pytest.mark.asyncio
    async def test_get_today_articles_non_itemlist(self):
        """Test skips non-ItemList JSON-LD."""
        navigator = PublicationNavigator()

        today_str = datetime.now().strftime("%B %d, %Y")
        json_ld = {
            "@type": "Organization",
            "name": "Test Org"
        }

        mock_script_element = AsyncMock()
        mock_script_element.inner_text = AsyncMock(return_value=json.dumps(json_ld))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script_element)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)
        navigator.page = mock_page

        articles, has_today = await navigator._get_today_articles(today_str)

        assert has_today is False
        assert len(articles) == 0


class TestCleanup:
    """Test cleanup functionality."""

    @pytest.mark.asyncio
    async def test_cleanup_full_success(self):
        """Test successful full cleanup."""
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

        await navigator.cleanup()

        mock_page.close.assert_called_once()
        mock_browser.close.assert_called_once()
        mock_playwright.stop.assert_called_once()
        assert navigator._authenticated is False
        assert navigator.page is None
        assert navigator.browser is None

    @pytest.mark.asyncio
    async def test_cleanup_action_returns_result(self):
        """Test cleanup action returns ToolResult."""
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

        result = await navigator._cleanup_action()

        assert result.success is True
        assert result.data["cleaned_up"] is True

    @pytest.mark.asyncio
    async def test_cleanup_partial_objects(self):
        """Test cleanup with only some objects initialized."""
        navigator = PublicationNavigator()

        mock_browser = AsyncMock()
        mock_browser.close = AsyncMock()

        navigator.browser = mock_browser
        navigator.page = None
        navigator._authenticated = True

        await navigator.cleanup()

        mock_browser.close.assert_called_once()
        assert navigator._authenticated is False

    @pytest.mark.asyncio
    async def test_cleanup_no_playwright(self):
        """Test cleanup when playwright not initialized."""
        navigator = PublicationNavigator()

        mock_page = AsyncMock()
        mock_page.close = AsyncMock()

        navigator.page = mock_page
        navigator.browser = None

        await navigator.cleanup()

        mock_page.close.assert_called_once()


class TestExceptions:
    """Test custom exception classes."""

    def test_navigator_error_inheritance(self):
        """Test NavigatorError is base exception."""
        assert issubclass(LoginError, NavigatorError)
        assert issubclass(ExtractionError, NavigatorError)
        assert issubclass(NavigatorError, Exception)

    def test_login_error_message(self):
        """Test LoginError with message."""
        error = LoginError("Test login error")
        assert str(error) == "Test login error"

    def test_extraction_error_message(self):
        """Test ExtractionError with message."""
        error = ExtractionError("Test extraction error")
        assert str(error) == "Test extraction error"


class TestToolInterface:
    """Test BaseTool interface compliance."""

    def test_implements_name_property(self):
        """Test tool implements name property."""
        navigator = PublicationNavigator()

        assert hasattr(navigator, 'name')
        assert isinstance(navigator.name, str)
        assert navigator.name == "publication_navigator"

    def test_implements_description_property(self):
        """Test tool implements description property."""
        navigator = PublicationNavigator()

        assert hasattr(navigator, 'description')
        assert isinstance(navigator.description, str)
        assert len(navigator.description) > 0

    @pytest.mark.asyncio
    async def test_implements_execute_method(self):
        """Test tool implements execute method."""
        navigator = PublicationNavigator()

        assert hasattr(navigator, 'execute')
        assert callable(navigator.execute)

    @pytest.mark.asyncio
    async def test_implements_cleanup_method(self):
        """Test tool implements cleanup method."""
        navigator = PublicationNavigator()

        assert hasattr(navigator, 'cleanup')
        assert callable(navigator.cleanup)
