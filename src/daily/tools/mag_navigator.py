"""
Publication navigator using Playwright for authentication and extraction.

Path: src/daily/tools/mag_navigator.py
"""

import json
import asyncio
from datetime import datetime, timedelta

from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout

from daily.models.article import Article
from daily.config.settings import settings
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger
from daily.utils.rate_limiter import RateLimiter

logger = get_logger(__name__)


class NavigatorError(Exception):
    """Base exception for navigator errors."""
    pass


class LoginError(NavigatorError):
    """Raised when login fails."""
    pass


class ExtractionError(NavigatorError):
    """Raised when content extraction fails."""
    pass


class PublicationNavigator(BaseTool):
    """
    Playwright-based navigation tool for publication services.

    Handles:
    - Browser session management with cookie persistence
    - Authentication (login with email/password)
    - Publication parent URL discovery
    - Article URL extraction from JSON-LD with pagination

    Example:
        >>> navigator = PublicationNavigator()
        >>> await navigator.execute("login")
        >>> result = await navigator.execute("extract_parent_url", publication_path="/IN/Publisher/Category/")
        >>> urls = await navigator.execute("extract_urls", parent_url=result.data["parent_url"])
    """

    def __init__(self):
        """Initialize navigator with rate limiter."""
        super().__init__()
        self.rate_limiter = RateLimiter(
            min_delay=settings.rate_limit_min_delay,
            max_delay=settings.rate_limit_max_delay
        )
        self.browser: Browser | None = None
        self.page: Page | None = None
        self._authenticated = False

    @property
    def name(self) -> str:
        """Get tool name."""
        return "publication_navigator"

    @property
    def description(self) -> str:
        """Get tool description."""
        return "Navigates publication sites using Playwright (login, URL discovery, article extraction)"

    async def execute(self, action: str, **kwargs) -> ToolResult:
        """
        Execute navigation action.

        Args:
            action: Action to perform (login, extract_parent_url, extract_urls, cleanup)
            **kwargs: Action-specific parameters

        Returns:
            ToolResult with success status and data
        """
        try:
            match action:
                case "login":
                    return await self._login()
                case "extract_parent_url":
                    publication_path = kwargs.get("publication_path")
                    return await self._discover_parent_url(publication_path)
                case "extract_urls":
                    parent_url = kwargs.get("parent_url")
                    return await self._extract_articles_url_and_desc(parent_url)
                case "cleanup":
                    return await self._cleanup_action()
                case _:
                    return ToolResult(
                        success=False,
                        data=None,
                        error=f"Unknown action: {action}"
                    )
        except Exception as e:
            logger.error(f"Navigator execute failed: {e}")
            return ToolResult(success=False, data=None, error=str(e))


    async def _login(self) -> ToolResult:
        """
        Authenticate with publication service.

        Returns:
            ToolResult with authenticated as True if login successful, False otherwise
        """
        await self._ensure_browser()
        if self.page is None:
            raise LoginError("Browser page not initialized")

        try:
            # Check existing cookies
            if await self._load_cookies():
                await self.rate_limiter.wait()
                await self.page.goto(str(settings.publication_base_url))
                if "login" not in self.page.url.lower():
                    logger.info("Reusing existing session from cookies")
                    self._authenticated = True
                    return ToolResult(
                        success=True, data={"authenticated": True}, error=None
                    )

            logger.info("Performing fresh login")

            # Email page
            await self.page.goto(f"{settings.publication_base_url}/login/email")
            await self.page.wait_for_selector(
                'input.lgn__inp',
                timeout=settings.playwright_timeout
            )

            email_field = self.page.locator('input.lgn__inp')
            await email_field.click()
            await self.rate_limiter.wait()
            for char in settings.publication_email:
                await email_field.type(char)
            await self.page.click('#continue_btn')
            await asyncio.sleep(4)

            # Password page
            await self.page.wait_for_selector(
                '#user-pass',
                timeout=settings.playwright_timeout
            )

            password_field = self.page.locator('#user-pass')
            await password_field.click()
            await self.rate_limiter.wait()
            for char in settings.publication_password:
                await password_field.type(char)
                await self.rate_limiter.wait()
            await self.page.click('#continue_btn')
            await self.page.wait_for_load_state(
                "networkidle",
                timeout=settings.playwright_timeout
            )

            # Consent page
            if "getconsert" in self.page.url.lower():
                logger.info("📋 Consent page detected")
                for i in range(1, 5):
                    await self.page.locator(f'input[name="pref{i}"][value="1"]').click()
                    await self.rate_limiter.wait()
                await self.page.click('#continue_btn')
                await self.rate_limiter.wait()

            await self.page.wait_for_load_state(
                "networkidle",
                timeout=settings.playwright_timeout
            )
            current_url = self.page.url

            if current_url.endswith("/login/email") or "error=" in current_url.lower():
                raise LoginError(f"Login failed: {current_url}")

            await self._save_cookies()
            logger.info(f"LOGIN SUCCESS: {self.page.url}")
            logger.info(f"Page title: {await self.page.title()}")

            self._authenticated = True
            return ToolResult(success=True, data={"authenticated": True}, error=None)

        except PlaywrightTimeout as e:
            raise LoginError(f"Login timeout: {e}")
        except Exception as e:
            raise LoginError(f"Login failed: {e}")


    async def _ensure_browser(self) -> None:
        """Ensure browser and page are initialized."""
        if self.browser is None or self.page is None:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=settings.playwright_headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...'
                ]
            )

            context_kwargs = {}
            if await self._load_cookies():
                context_kwargs["storage_state"] = str(settings.playwright_cookies_file)

            context = await self.browser.new_context(**context_kwargs)
            self.page = await context.new_page()
            logger.info("Browser initialized")


    async def _load_cookies(self) -> bool:
        """Check if cookie file exists."""
        cookie_file = settings.playwright_cookies_file
        if cookie_file.exists():
            logger.debug(f"Found existing cookies at {cookie_file}")
            return True
        return False


    async def _save_cookies(self) -> None:
        """Save current browser cookies to disk."""
        if self.page is None:
            return

        storage_state = await self.page.context.storage_state()
        cookie_file = settings.playwright_cookies_file
        cookie_file.parent.mkdir(parents=True, exist_ok=True)
        cookie_file.write_text(json.dumps(storage_state, indent=2))
        logger.debug(f"Saved cookies to {cookie_file}")


    async def _discover_parent_url(self, publication_path: str | None) -> ToolResult:
        """
        Discover parent_url for a publication_path and return as ToolResult.
        """
        if not publication_path:
            return ToolResult(
                success=False, data=None, error="publication_path required"
            )
        if not self._authenticated:
            return ToolResult(
                success=False, data=None, error="Must login first"
            )
        if self.page is None:
            return ToolResult(
                success=False, data=None, error="Browser/page not initialized"
            )

        try:
            # 1) Build and open publication URL
            url = f"{settings.publication_base_url}{publication_path}"
            await self.rate_limiter.wait()
            await self.page.goto(url, timeout=settings.playwright_timeout)

            # 2) Close modal overlay (keep your logic)
            await asyncio.sleep(3)
            await self.page.keyboard.press("Escape")
            await self.page.evaluate("document.getElementById('mdpOverlay')?.remove()")

            # 3) Find read_stories link and get href
            locator = self.page.locator("a.read_stories")
            await locator.wait_for(timeout=settings.playwright_timeout)
            href = await locator.get_attribute("href")

            if not href:
                raise ExtractionError("read_stories link has no href attribute")

            # 4) Click link and wait for navigation
            await self.rate_limiter.wait()
            await locator.click()
            await self.page.wait_for_load_state("networkidle")

            logger.info(f"✅ Navigated to articles page: {self.page.url}")

            # 5) Wrap result in ToolResult (same API as before)
            return ToolResult(success=True, data={"parent_url": href}, error=None)

        except PlaywrightTimeout as e:
            return ToolResult(success=False, data=None, error=f"Timeout: {e}")
        except ExtractionError as e:
            return ToolResult(success=False, data=None, error=str(e))
        except Exception as e:
            return ToolResult(success=False, data=None, error=f"Extraction failed: {e}")


    async def _extract_articles_url_and_desc(self, parent_url: str | None ) -> ToolResult:
        """
        Extract TODAY's article URLs and description from current page + pagination
        using Next button.

        Args:
            parent_url: For logging (confirms correct newspaper)

        Returns:
            List of unique article URLs and description from today
        """
        if not parent_url:
            return ToolResult(success=False, data=None, error="parent_url required")

        if not self._authenticated:
            return ToolResult(success=False, data=None, error="Must login first")

        if self.page is None:
            return ToolResult(
                success=False, data=None, error="Browser/page not initialized"
            )

        today_str = datetime.now().strftime("%B %d, %Y")
        logger.info(f"🔍 Extracting today's articles from: {parent_url}")

        # NEW: Check if the path contains "/US/" to handle timezone delays
        is_us_paper = "/US/" in parent_url

        all_articles: list[Article] = []
        page_num = 1

        while True:
            logger.info(f"📄 Page {page_num}")

            # Extract from CURRENT page
            page_articles, has_today = await self._get_today_articles(today_str, is_us_paper)
            all_articles.extend(page_articles)
            logger.info(
                f"Page {page_num}: {len(page_articles)} new, total: {len(page_articles)}"
            )

            if not has_today:
                logger.info("No more today's articles")
                break

            # Click Next button
            next_btn = self.page.locator('a.pagination-previous[aria-label="Next"]')
            if await next_btn.count() == 0:
                logger.info("No Next button")
                break

            await self.rate_limiter.wait()
            await next_btn.click()
            await self.page.wait_for_load_state("networkidle")
            await asyncio.sleep(2)
            page_num += 1

        logger.info(f"✅ Found {len(all_articles)} today's articles")
        return ToolResult(success=True, data=all_articles, error=None)


    async def _get_today_articles(self, today_str: str, is_us_paper: bool = False) -> tuple[list[Article], bool]:
        """
        Extract today's articles from current page only.

        Returns:
            (article_urls, has_matched_articles)
        """
        if self.page is None:
            return [], False

        # Calculate Yesterday ONLY for US papers
        yesterday_str = None
        if is_us_paper:
            today_dt = datetime.strptime(today_str, "%B %d, %Y")
            yesterday_str = (today_dt - timedelta(days=1)).strftime("%B %d, %Y")

        scripts = self.page.locator('script[type="application/ld+json"]')

        articles: list[Article] = []
        has_match = False

        count = await scripts.count()

        for i in range(count):
            try:
                data = json.loads(await scripts.nth(i).inner_text())
                if data.get("@type") == "ItemList":
                    for item in data.get("itemListElement", []):
                        article = item.get("item", {})
                        name = article.get("name", "")

                        # Logic: Today for everyone, Yesterday ONLY if US
                        today = today_str in name
                        yesterday = yesterday_str in name if is_us_paper else False

                        if today or yesterday:
                            has_match = True
                            url = article.get("url")
                            description = article.get("description")
                            if url and description:
                                publisher = name.split("-", 1)[0].strip() if "-" in name else "Unknown"
                                article = Article(
                                    url=url,
                                    description=description,
                                    publisher = publisher
                                )
                                articles.append(article)
            except:
                continue

        return articles, has_match


    async def _cleanup_action(self) -> ToolResult:
        """
        Handle cleanup action.
        """
        await self.cleanup()
        return ToolResult(success=True, data={"cleaned_up": True}, error=None)


    async def cleanup(self) -> None:
        """
        Full cleanup - browser + playwright engine.
        """
        try:
            if self.page:
                await self.page.close()
                self.page = None
            if self.browser:
                await self.browser.close()
                self.browser = None
            if hasattr(self, 'playwright') and self.playwright:
                await self.playwright.stop()
                self.playwright = None

            self._authenticated = False
            logger.info("✅ FULL CLEANUP - No leaks!")
        except Exception as e:
            logger.warning(f"Cleanup warning: {e}")
