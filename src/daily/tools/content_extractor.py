"""
Simple content extractor - Schema.org JSON-LD first, HTML fallback

Path: src/daily/tools/content_extractor.py
"""

import json
import re
import httpx
from bs4 import BeautifulSoup

from daily.config.settings import settings
from daily.models.article import Article
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger
from daily.utils.rate_limiter import RateLimiter

logger = get_logger(__name__)


class ContentExtractor(BaseTool):
    """
    Tool for fetching and extracting article content from URLs.

    Uses httpx with authenticated cookies from Navigator for HTTP requests.
    Extraction strategy:
    1. Schema.org JSON-LD (primary - clean structured data)
    2. HTML tags (fallback - manual parsing)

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
        self.client = None
        self._cookies = None

    @property
    def name(self) -> str:
        """Get tool name."""
        return "content_extractor"

    @property
    def description(self) -> str:
        """Get tool description."""
        return "Fetches article HTML with authenticated session and extracts content using Schema.org JSON-LD"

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

        # Initialize client if needed
        if not self.client:
            cookies = {c['name']: c['value'] for c in self._cookies} if self._cookies else {}
            self.client = httpx.AsyncClient(
                timeout=settings.request_timeout,
                follow_redirects=True,
                headers={"User-Agent": settings.user_agent},
                cookies=cookies
            )

        try:
            # Rate limit
            await self.rate_limiter.wait()

            # Fetch HTML
            logger.debug(f"Fetching article: {url}")
            response = await self.client.get(url)
            response.raise_for_status()

            html = response.text
            logger.debug(f"Fetched {len(html)} bytes from {url}")

            # Parse HTML
            soup = BeautifulSoup(html, 'lxml')

            # Try JSON-LD first
            data = self._get_jsonld(soup)

            # Fallback to HTML
            if not data or not data.get('content'):
                logger.debug("JSON-LD failed, trying HTML extraction")
                data = self._get_html(soup)

            # Validate
            if not data.get('title'):
                return ToolResult(success=False, data=None, error="Could not extract title")

            if not data.get('content') or len(data['content']) < 100:
                return ToolResult(success=False, data=None, error="Could not extract content")

            # Create Article
            article = Article(
                url=url,
                title=data['title'],
                description=data.get('description') or data['title'],
                content=data['content'],
                author=data.get('author'),
                publisher=data.get('publisher'),
                date=data.get('date')
            )

            logger.info(f"Extracted article: {article.title[:50]}... ({len(article.content)} chars)")
            return ToolResult(success=True, data=article, error=None)

        except httpx.TimeoutException as e:
            logger.error(f"Timeout fetching {url}: {e}")
            return ToolResult(success=False, data=None, error=f"Request Timeout: {e}")

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching {url}: {e}")
            return ToolResult(success=False, data=None, error=f"HTTP {e.response.status_code}: {e}")

        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return ToolResult(success=False, data=None, error=f"Extraction failed: {e}")

    def _get_jsonld(self, soup: BeautifulSoup) -> dict:
        """
        Extract article from Schema.org JSON-LD.

        Args:
            soup: BeautifulSoup parsed HTML

        Returns:
            Dict with title, author, publisher, content, description, date or empty dict
        """
        scripts = soup.find_all('script', type='application/ld+json')

        for script in scripts:
            try:
                data = json.loads(script.string)
                items = data if isinstance(data, list) else [data]

                for item in items:
                    if item.get('@type') == 'Article':
                        # Extract author
                        author = item.get('author')
                        if isinstance(author, dict):
                            author = author.get('name', '')
                        author = re.sub(r'^By\s+', '', str(author), flags=re.IGNORECASE).strip()

                        # Extract publisher
                        publisher = None
                        pub = item.get('publisher')
                        if isinstance(pub, dict):
                            publisher = pub.get('name', '').strip()
                        elif isinstance(pub, str):
                            publisher = pub.strip()

                        result = {
                            'title': item.get('headline', '').strip(),
                            'author': author or None,
                            'publisher': publisher,
                            'content': item.get('articleBody', '').strip(),
                            'description': item.get('description', '').strip(),
                            'date': item.get('datePublished')
                        }

                        if result['content'] and len(result['content']) > 100:
                            logger.info("✅ Extracted from Schema.org JSON-LD")
                            return result

            except (json.JSONDecodeError, KeyError, TypeError) as e:
                logger.debug(f"JSON-LD parse error: {e}")
                continue

        return {}

    def _get_html(self, soup: BeautifulSoup) -> dict:
        """
        Extract article from HTML tags (fallback).

        Args:
            soup: BeautifulSoup parsed HTML

        Returns:
            Dict with title, author, publisher, content, description
        """

        # Extract title
        title = None
        h1 = soup.find('h1', class_='title') or soup.find('h1')
        if h1:
            title = h1.get_text(strip=True)
        elif soup.find('title'):
            title = soup.find('title').get_text(strip=True)

        # Extract author
        author = None
        author_elem = soup.find('p', class_='author')
        if author_elem:
            author = author_elem.get_text(strip=True)
            author = re.sub(r'^[-\xa0\s]+', '', author).strip()

        # Extract publisher
        publisher = None
        pub_meta = soup.find('meta', property='og:site_name')
        if pub_meta:
            publisher = pub_meta.get('content', '').strip()

        # Extract description
        description = None
        desc_elem = soup.find('p', class_='shortDesc')
        if desc_elem:
            description = desc_elem.get_text(strip=True)

        # Extract content - try multiple strategies
        content = None

        # Strategy 1: Magzter structure (<div class="ct">)
        ct_div = soup.find('div', class_='ct')
        if ct_div:
            paras = ct_div.find_all('p', style=True)
            content_paras = [
                p.get_text(strip=True)
                for p in paras
                if 'font-size' in p.get('style', '')
            ]
            if content_paras:
                content = '\n\n'.join(content_paras)

        # Strategy 2: Article tag
        if not content:
            article_tag = soup.find('article')
            if article_tag:
                paras = article_tag.find_all('p')
                if paras:
                    content = '\n\n'.join(p.get_text(strip=True) for p in paras)

        # Strategy 3: Generic containers
        if not content:
            for selector in ['main', 'div.content', 'div.article-body']:
                container = soup.select_one(selector)
                if container:
                    paras = container.find_all('p')
                    if paras:
                        content = '\n\n'.join(p.get_text(strip=True) for p in paras)
                        break

        logger.debug(f"HTML extraction: title={bool(title)}, content={len(content or '')} chars")

        return {
            'title': title,
            'author': author,
            'publisher': publisher,
            'content': content,
            'description': description,
            'date': None
        }
