
"""
Content extraction tool for fetching and parsing articles.

Path: src/daily/tools/content_extractor.py
"""

import httpx
from httpx import TimeoutException, HTTPStatusError

from daily.config.settings import settings
from daily.models.article import Article
from daily.tools.base_tool import BaseTool, ToolResult
from daily.tools.html_parser import HTMLParser
from daily.utils.logger import get_logger
from daily.utils.rate_limiter import RateLimiter

logger = get_logger(__name__)


class ContentExtractor(BaseTool):
    """
    Tool for fetching and extracting article content from URLs.

    Uses httpx with authenticated cookies from Navigator for HTTP requests,
    trafilatura for content extraction, and BeautifulSoup for metadata.

    Example:
        >>> extractor = ContentExtractor()
        >>> await extractor.set_cookies(cookies_from_navigator)
        >>> result = await extractor.execute(url="https://example.com/article")
        >>> if result.success:
        ...     article = result.data
    """

    def __init__(self):
        """Initialize extractor with rate limiter and HTTP client."""
        self.rate_limiter = RateLimiter(
            min_delay=settings.rate_limit_min_delay,
            max_delay=settings.rate_limit_max_delay
        )
        self.client: httpx.AsyncClient | None = None
        self.parser = HTMLParser()
        self._cookies: list[dict] | None = None

    @property
    def name(self) -> str:
        """Get tool name."""
        return "content_extractor"

    @property
    def description(self) -> str:
        """Get tool description."""
        return "Fetches article HTML with authenticated session and extracts content " \
        "using trafilatura"

    def set_cookies(self, cookies: list[dict]) -> None:
        """
        Set authentication cookies from Navigator.

        Args:
            cookies: List of cookie dicts from page.context.cookies()

        Example:
            >>> cookies = await navigator.page.context.cookies()
            >>> extractor.set_cookies(cookies)
        """
        self._cookies = cookies
        logger.debug(f"Set {len(cookies)} cookies for authenticated requests")

        # Recreate client with cookies
        if self.client:
            # Close existing client
            import asyncio
            asyncio.create_task(self.client.aclose())

        cookie_dict = {c['name']: c['value'] for c in cookies}
        self.client = httpx.AsyncClient(
            timeout=settings.request_timeout,
            follow_redirects=True,
            headers={"User-Agent": settings.user_agent},
            cookies=cookie_dict
        )


    async def execute(self, url: str) -> ToolResult:
        """
        Extract article content from URL.

        Args:
            url: Article URL to fetch and parse

        Returns:
            ToolResult with Article model or error

        Example:
            >>> result = await extractor.execute("https://example.com/article")
            >>> article = result.data
        """

        # Ensure client is initialized
        if self.client is None:
            if self._cookies:
                cookie_dict = { c['name'] : c['value'] for c in self._cookies}
                self.client = httpx.AsyncClient(
                    timeout=settings.request_timeout,
                    follow_redirects=True,
                    headers={"User-Agent": settings.user_agent},
                    cookies=cookie_dict
                )
            else:
                # Initialize without cookies (may fail for protected content)
                logger.warning("No cookies set - requests may fail for protected content")
                self.client = httpx.AsyncClient(
                    timeout=settings.request_timeout,
                    follow_redirects=True,
                    headers={"User-Agent": settings.user_agent}
                )

        try:
            # Rate limit
            await self.rate_limiter.wait()

            # Fetch HTML
            logger.debug(f"fetching article: {url}")
            response = await self.client.get(url)
            response.raise_for_status()

            html = response.text
            logger.debug(f"Fetched {len(html)} bytes from {url}")

            # Extract content
            metadata = self.parser.extract_article_content(html, url)

            # Validate required fields
            if not metadata["title"]:
                return ToolResult(
                    success=False,
                    data=None,
                    error="Could not extract title"
                )

            if not metadata["content"]:
                return ToolResult(
                    success=False,
                    data=None,
                    error="Could not extract content"
                )

            # Create Article model
            article = Article(
                title=metadata["title"],
                short_desc=metadata["short_desc"],
                content=metadata["content"],
                url=url,
                author=metadata["author"]
            )

            logger.info(f"Extracted article: {article.title[:50]}...")
            return ToolResult(success=True, data=article, error=None)

        except TimeoutException as e:
            logger.error(f"Timeout fetching {url}: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"Request Timeout: {e}"
            )

        except HTTPStatusError as e:
            logger.error(f"HTTP error fetching {url}: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"HTTP {e.response.status_code}: {e}"
            )

        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"Extraction failed: {e}"
            )




