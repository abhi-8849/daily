"""
Tests for PublicationNavigator tool.

Path: tests/test_tools/test_mag_navigator.py
"""

import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

from daily.tools.mag_navigator import PublicationNavigator, LoginError, ExtractionError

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
        assert navigator.rate_limiter.min_delay >= 1.0

class TestLogin:
    """Test login functionality."""

    @pytest.mark.asyncio
    async def test_login_fresh_session(self, mocker):
        """Test login with no existing cookies."""
        navigator = PublicationNavigator()

        # Mock page
        mock_page = AsyncMock()
        mock_page.url = "https://example.com/dashboard"
        mock_page.goto = AsyncMock()
        mock_page.wait_for_selector = AsyncMock()
        mock_page.click = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.keyboard.press = AsyncMock()
        mock_page.evaluate = AsyncMock()

        # Mock locator for email/password
        mock_locator = Mock()
        mock_locator.click = AsyncMock()
        mock_locator.type = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)

        # Mock context for storage
        mock_context = Mock()
        mock_context.storage_state = AsyncMock(return_value={"cookies": []})
        mock_page.context = mock_context

        navigator.page = mock_page
        navigator.browser = Mock()

        # Mock cookie operations
        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))
        mocker.patch.object(navigator, '_save_cookies', AsyncMock())
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())

        # Mock rate limiter
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        # Perform login
        success = await navigator.login()

        assert success is True
        assert navigator._authenticated is True

    @pytest.mark.asyncio
    async def test_login_reuse_cookies(self, mocker):
        """Test login with existing valid cookies."""
        navigator = PublicationNavigator()

        # Mock page (not on login page)
        mock_page = AsyncMock()
        mock_page.url = "https://example.com/dashboard"
        mock_page.goto = AsyncMock()

        navigator.page = mock_page
        navigator.browser = Mock()

        # Mock cookie loading (cookies exist and valid)
        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=True))
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        # Perform login
        success = await navigator.login()

        assert success is True
        assert navigator._authenticated is True

    @pytest.mark.asyncio
    async def test_login_failure_timeout(self, mocker):
        """Test login timeout scenario."""
        from playwright.async_api import TimeoutError as PlaywrightTimeout

        navigator = PublicationNavigator()

        # Mock page that times out
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(side_effect=PlaywrightTimeout("Timeout"))

        navigator.page = mock_page
        navigator.browser = Mock()

        mocker.patch.object(navigator, '_load_cookies', AsyncMock(return_value=False))
        mocker.patch.object(navigator, '_ensure_browser', AsyncMock())
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        # Should raise LoginError
        with pytest.raises(LoginError) as exc_info:
            await navigator.login()

        assert "timeout" in str(exc_info.value).lower()


class TestDiscoverParentURL:
    """Test parent URL discovery."""

    @pytest.mark.asyncio
    async def test_discover_parent_url_success(self, mocker):
        """Test successful parent URL extraction."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        # Mock page
        mock_locator = Mock()
        mock_locator.wait_for = AsyncMock()
        mock_locator.get_attribute = AsyncMock(
            return_value="/stories/Newspaper/1212/Financial-Express"
        )
        mock_locator.click = AsyncMock()

        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.locator = Mock(return_value=mock_locator)
        mock_page.keyboard.press = AsyncMock()
        mock_page.evaluate = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.url = "https://example.com/stories/..."

        navigator.page = mock_page
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        # Discover parent URL
        parent_url = await navigator._discover_parent_url("/IN/Publisher/Publication/")

        assert parent_url == "/stories/Newspaper/1212/Financial-Express"

    @pytest.mark.asyncio
    async def test_discover_parent_url_not_authenticated(self):
        """Test discover fails if not logged in."""
        navigator = PublicationNavigator()
        navigator.page = AsyncMock()
        navigator._authenticated = False

        with pytest.raises(ExtractionError) as exc_info:
            await navigator._discover_parent_url("/IN/Publisher/Publication/")

        assert "must login" in str(exc_info.value).lower()


    @pytest.mark.asyncio
    async def test_extract_urls_single_page(self, mocker):
        """Test extraction from single page."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        # Mock _get_today_articles
        mocker.patch.object(
            navigator,
            '_get_today_articles',
            AsyncMock(return_value=(["url1", "url2"], False))  # No more today
        )

        # Mock page
        mock_page = AsyncMock()
        navigator.page = mock_page

        # Extract URLs
        urls = await navigator.extract_article_urls("/stories/Newspaper/1212/...")

        assert len(urls) == 2
        assert "url1" in urls
        assert "url2" in urls

    @pytest.mark.asyncio
    async def test_extract_urls_multiple_pages(self, mocker):
        """Test extraction with pagination."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        # Mock pagination: 3 pages, then no more
        mock_get_articles = AsyncMock(
            side_effect=[
                (["url1", "url2"], True),   # Page 1: has today
                (["url3", "url4"], True),   # Page 2: has today
                (["url5"], True),           # Page 3: has today
                ([], False)                 # Page 4: no today
            ]
        )
        mocker.patch.object(navigator, '_get_today_articles', mock_get_articles)

        # Mock Next button
        mock_next_btn = Mock()
        mock_next_btn.count = AsyncMock(return_value=1)
        mock_next_btn.click = AsyncMock()

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_next_btn)
        mock_page.wait_for_load_state = AsyncMock()

        navigator.page = mock_page
        mocker.patch.object(navigator.rate_limiter, 'wait', AsyncMock())

        # Extract URLs
        urls = await navigator.extract_article_urls("/stories/...")

        assert len(urls) == 5

    @pytest.mark.asyncio
    async def test_extract_urls_no_next_button(self, mocker):
        """Test extraction when no Next button (single page)."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mocker.patch.object(
            navigator,
            '_get_today_articles',
            AsyncMock(return_value=(["url1"], True))
        )

        # Mock Next button doesn't exist
        mock_next_btn = Mock()
        mock_next_btn.count = AsyncMock(return_value=0)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_next_btn)

        navigator.page = mock_page

        urls = await navigator.extract_article_urls("/stories/...")

        assert len(urls) == 1


class TestGetTodayArticles:
    """Test today's article filtering."""

    @pytest.mark.asyncio
    async def test_get_today_articles_success(self, mocker):
        """Test extracting today's articles from JSON-LD."""
        from datetime import datetime

        navigator = PublicationNavigator()
        navigator._authenticated = True

        today_str = datetime.now().strftime("%B %d, %Y")

        # Mock JSON-LD with today's articles
        json_ld_data = {
            "@type": "ItemList",
            "itemListElement": [
                {"item": {"name": f"Article 1 - {today_str}", "url": "url1"}},
                {"item": {"name": "Old Article", "url": "url_old"}},
                {"item": {"name": f"Article 2 - {today_str}", "url": "url2"}}
            ]
        }

        # Mock page scripts
        mock_script = Mock()
        mock_script.inner_text = AsyncMock(return_value=json.dumps(json_ld_data))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)

        navigator.page = mock_page

        # Get today's articles
        urls, has_today = await navigator._get_today_articles(today_str)

        assert has_today is True
        assert len(urls) == 2
        assert "url1" in urls
        assert "url2" in urls
        assert "url_old" not in urls


    @pytest.mark.asyncio
    async def test_get_today_articles_none_today(self, mocker):
        """Test when no today's articles found."""
        from datetime import datetime

        navigator = PublicationNavigator()
        navigator._authenticated = True

        today_str = datetime.now().strftime("%B %d, %Y")

        # Mock JSON-LD with no today's articles
        json_ld_data = {
            "@type": "ItemList",
            "itemListElement": [
                {"item": {"name": "Old Article 1", "url": "url1"}},
                {"item": {"name": "Old Article 2", "url": "url2"}}
            ]
        }

        mock_script = Mock()
        mock_script.inner_text = AsyncMock(return_value=json.dumps(json_ld_data))

        mock_scripts = Mock()
        mock_scripts.count = AsyncMock(return_value=1)
        mock_scripts.nth = Mock(return_value=mock_script)

        mock_page = AsyncMock()
        mock_page.locator = Mock(return_value=mock_scripts)

        navigator.page = mock_page

        urls, has_today = await navigator._get_today_articles(today_str)

        assert has_today is False
        assert len(urls) == 0


class TestExecuteMethod:
    """Test execute() dispatcher method."""

    @pytest.mark.asyncio
    async def test_execute_login_action(self, mocker):
        """Test execute with login action."""
        navigator = PublicationNavigator()

        mocker.patch.object(navigator, 'login', AsyncMock(return_value=True))

        result = await navigator.execute("login")

        assert result.success is True

    @pytest.mark.asyncio
    async def test_execute_extract_parent_url_action(self, mocker):
        """Test execute with extract_parent_url action."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mocker.patch.object(
            navigator,
            '_discover_parent_url',
            AsyncMock(return_value="/stories/Newspaper/21219/...")
        )

        result = await navigator.execute(
            "extract_parent_url",
            publication_path="/IN/Publisher/Publication/"
        )

        assert result.success is True

    @pytest.mark.asyncio
    async def test_execute_extract_urls_action(self, mocker):
        """Test execute with extract_urls action."""
        navigator = PublicationNavigator()
        navigator._authenticated = True

        mocker.patch.object(
            navigator,
            'extract_article_urls',
            AsyncMock(return_value=["url1", "url2"])
        )

        result = await navigator.execute(
            "extract_urls",
            parent_url="/stories/..."
        )

        assert result.success is True

# class TestCleanup:
#     """Test browser cleanup."""

#     @pytest.mark.asyncio
#     async def test_cleanup_closes_browser(self, mocker):
#         """Test cleanup closes browser and resets state."""
#         navigator = PublicationNavigator()

#         # Setup state
#         mock_browser = AsyncMock()
#         navigator.browser = mock_browser
#         navigator.page = Mock()
#         navigator._authenticated = True

#         # Test cleanup
#         await navigator.cleanup()

#         # Verify behavior
#         mock_browser.close.assert_called_once()
#         assert navigator._authenticated is False
