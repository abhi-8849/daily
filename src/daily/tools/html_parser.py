"""
HTML parsing utilities for article content extraction.

Path: src/daily/tools/html_parser.py
"""

from bs4 import BeautifulSoup
from trafilatura import extract

from daily.utils.logger import get_logger

logger = get_logger(__name__)


class HTMLParser:
    """
    Utility class for parsing article content from HTML.

    Uses trafilatura as primary extraction method with BeautifulSoup fallback.

    Example:
        >>> parser = HTMLParser()
        >>> metadata = parser.extract_article_content(html, url)
        >>> print(metadata["title"])
    """

    @staticmethod
    def extract_article_content(html: str, url: str) -> dict[str, str | None]:
        """
        Extract article content using trafilatura + BeautifulSoup fallback.

        Args:
            html: Article page HTML
            url: Article URL (for trafilatura)

        Returns:
            Dict with keys: title, short_desc, author, content

        Example:
            >>> html = "<html>...</html>"
            >>> data = HTMLParser.extract_article_content(html, "https://example.com/article")
            >>> data["content"]
            'Full article text...'
        """
        metadata: dict[str, str | None] = {
            "title": None,
            "short_desc": None,
            "author": None,
            "content": None
        }

        try:
            # PRIMARY: Use trafilatura (best for article extraction)
            content = extract(
                html,
                url=url,
                include_comments=False,
                include_tables=False,
                no_fallback=False,
                deduplicate=True
            )

            if content and len(content) > 50:
                metadata['content'] = content
                logger.debug(f"Extracted content via trafilatura: {len(content)} chars")
            else:
                logger.warning("Trafilatura extraction failed or short, using fallback")

            # Parse HTML for metadata extraction
            soup = BeautifulSoup(html, 'lxml')

            # Extract all metadata
            metadata["title"] = HTMLParser._extract_title(soup)
            metadata["short_desc"] = HTMLParser._extract_description(soup)
            metadata["author"] = HTMLParser._extract_author(soup)

            # If trafilatura failed, use BeautifulSoup fallback
            if not metadata["content"]:
                metadata["content"] = HTMLParser._extract_content_fallback(soup)

            logger.debug(
                f"Final extraction: title={bool(metadata['title'])}, "
                f"content={bool(metadata['content'])}"
            )
            return metadata

        except Exception as e:
            logger.error(f"Error extracting article content: {e}")
            return metadata


    # ========== PRIVATE HELPER METHODS ==========

    @staticmethod
    def _safe_get_text(element, attr: str | None = None) -> str:
        """
        Safely extract text from BeautifulSoup element.
        """
        if not element:
            return ''
        try:
            if attr:
                value = element.get(attr, '')
                return str(value).strip() if value else ''
            else:
                return element.get_text(strip=True)
        except (AttributeError, TypeError):
            return ''


    # ========== METADATA EXTRACTION METHODS ==========

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str | None:
        """
        Extract article title.
        """
        title_elem = soup.find('h1', class_='title')
        if title_elem:
            return HTMLParser._safe_get_text(title_elem)
        return None


    @staticmethod
    def _extract_description(soup: BeautifulSoup) -> str | None:
        """
        Extract article short description.
        """
        desc_elem = soup.find('p', class_='shortDesc')
        if desc_elem:
            return HTMLParser._safe_get_text(desc_elem)
        return None


    @staticmethod
    def _extract_author(soup: BeautifulSoup) -> str | None:
        """
        Extract article author.
        """
        author_elem = soup.find('p', class_='author')
        if author_elem:
            author = HTMLParser._safe_get_text(author_elem)
            return author.lstrip('-\xa0 ').strip() if author else None
        return None


    @staticmethod
    def _extract_content_fallback(soup: BeautifulSoup) -> str | None:
        """
        Extract content.
        """
        # Get main content div
        ct_div = soup.find('div', class_='ct')
        if ct_div:
            paras = ct_div.find_all('p')
            content = '\n\n'.join(HTMLParser._safe_get_text(p) for p in paras)
            return content if len(content) > 100 else None
        return None

    # ========== UTILITY METHODS ==========

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Clean extracted text [web:91].

        Args:
            text: Raw text string

        Returns:
            Cleaned text

        Example:
            >>> text = "   Multiple   spaces   here   "
            >>> HTMLParser.clean_text(text)
            'Multiple spaces here'
        """
        if not text:
            return ""

        import re

        # Strip leading/trailing whitespace
        text = text.strip()

        # Normalize multiple spaces to single space
        text = re.sub(r'\s+', ' ', text)

        # Remove zero-width characters
        text = re.sub(r'[\u200b\u200c\u200d\ufeff]', '', text)

        return text
