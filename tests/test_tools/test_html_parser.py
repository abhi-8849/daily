"""
Tests for HTMLParser utility.

Path: tests/test_tools/test_html_parser.py
"""

import pytest
from bs4 import BeautifulSoup

from daily.tools.html_parser import HTMLParser


class TestExtractArticleContent:
    """Test article content extraction."""

    def test_extract_content_full(self):
        """Test extraction with all metadata present."""
        html = '''
        <html>
            <head>
                <meta name="author" content="John Doe">
                <meta name="description" content="Article description">
            </head>
            <body>
                <h1 class="title">Article Title</h1>
                <p class="shortDesc">Short description here</p>
                <p class="author">- John Doe</p>
                <div class="ct">
                    <p>First paragraph of content.</p>
                    <p>Second paragraph of content.</p>
                </div>
            </body>
        </html>
        '''

        metadata = HTMLParser.extract_article_content(html, "https://example.com/article")

        assert metadata["title"] == "Article Title"
        assert metadata["short_desc"] == "Short description here"
        assert metadata["author"] == "John Doe"
        assert metadata["content"] is not None

    def test_extract_content_minimal(self):
        """Test extraction with minimal HTML."""
        html = '''
        <html>
            <body>
                <h1 class="title">Title Only</h1>
                <div class="ct"><p>Short content here that is not very long.</p></div>
            </body>
        </html>
        '''

        metadata = HTMLParser.extract_article_content(html, "https://example.com/article")

        assert metadata["title"] == "Title Only"

    def test_extract_content_empty_html(self):
        """Test extraction with empty HTML."""
        html = '<html></html>'

        metadata = HTMLParser.extract_article_content(html, "https://example.com/article")

        assert metadata["title"] is None
        assert metadata["content"] is None


class TestExtractTitle:
    """Test title extraction."""

    def test_extract_title_from_h1_class(self):
        """Test title from h1.title."""
        html = '<html><body><h1 class="title">Test Title</h1></body></html>'
        soup = HTMLParser._extract_title(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup == "Test Title"

    def test_extract_title_not_found(self):
        """Test when no title found."""
        html = '<html><body></body></html>'
        soup = HTMLParser._extract_title(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup is None


class TestExtractDescription:
    """Test description extraction."""

    def test_extract_description_from_shortdesc(self):
        """Test description from p.shortDesc."""
        html = '<html><body><p class="shortDesc">Test description here</p></body></html>'
        soup = HTMLParser._extract_description(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup == "Test description here"

    def test_extract_description_not_found(self):
        """Test when no description found."""
        html = '<html><body></body></html>'
        soup = HTMLParser._extract_description(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup is None


class TestExtractAuthor:
    """Test author extraction."""

    def test_extract_author_from_p_class(self):
        """Test author from p.author."""
        html = '<html><body><p class="author">- Jane Smith</p></body></html>'
        soup = HTMLParser._extract_author(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup == "Jane Smith"

    def test_extract_author_strips_prefix(self):
        """Test author prefix stripping."""
        html = '<html><body><p class="author">-\xa0 John Doe</p></body></html>'
        soup = HTMLParser._extract_author(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup == "John Doe"

    def test_extract_author_not_found(self):
        """Test when no author found."""
        html = '<html><body></body></html>'
        soup = HTMLParser._extract_author(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup is None


class TestExtractContentFallback:
    """Test fallback content extraction."""

    def test_extract_content_from_ct_div(self):
        html = '''
        <html>
            <body>
                <div class="ct">
                    <p>This is the first paragraph with sufficient length.</p>
                    <p>This is the second paragraph for testing the fallback extraction.</p>
                </div>
            </body>
        </html>
        '''

        content = HTMLParser._extract_content_fallback(BeautifulSoup(html, 'lxml'))

        assert content is not None
        assert len(content) > 100
        assert "first paragraph" in content.lower()
        assert "second paragraph" in content.lower()


    def test_extract_content_no_container(self):
        """Test when no content container found."""
        html = '<html><body><div>Not an article</div></body></html>'
        soup = HTMLParser._extract_content_fallback(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup is None

    def test_extract_content_too_short(self):
        """Test when content too short."""
        html = '<html><body><div class="ct"><p>Short</p></div></body></html>'
        soup = HTMLParser._extract_content_fallback(
            __import__('bs4').BeautifulSoup(html, 'lxml')
        )

        assert soup is None


class TestSafeGetText:
    """Test safe text extraction helper."""

    def test_safe_get_text_success(self):
        """Test successful text extraction."""
        html = '<html><body><p>Test text</p></body></html>'
        soup = __import__('bs4').BeautifulSoup(html, 'lxml')
        p_tag = soup.find('p')

        result = HTMLParser._safe_get_text(p_tag)

        assert result == "Test text"

    def test_safe_get_text_with_attr(self):
        """Test attribute extraction."""
        html = '<html><body><a href="/test">Link</a></body></html>'
        soup = __import__('bs4').BeautifulSoup(html, 'lxml')
        a_tag = soup.find('a')

        result = HTMLParser._safe_get_text(a_tag, 'href')

        assert result == "/test"

    def test_safe_get_text_none_element(self):
        """Test with None element."""
        result = HTMLParser._safe_get_text(None)

        assert result == ""

    def test_safe_get_text_missing_attr(self):
        """Test with missing attribute."""
        html = '<html><body><p>Text</p></body></html>'
        soup = __import__('bs4').BeautifulSoup(html, 'lxml')
        p_tag = soup.find('p')

        result = HTMLParser._safe_get_text(p_tag, 'nonexistent')

        assert result == ""


class TestCleanText:
    """Test text cleaning utility."""

    def test_clean_text_basic(self):
        """Test basic text cleaning."""
        text = "   Multiple   spaces   here   "

        cleaned = HTMLParser.clean_text(text)

        assert cleaned == "Multiple spaces here"

    def test_clean_text_newlines(self):
        """Test cleaning text with newlines."""
        text = "Line 1\n\n\nLine 2"

        cleaned = HTMLParser.clean_text(text)

        assert cleaned == "Line 1 Line 2"

    def test_clean_text_empty(self):
        """Test cleaning empty text."""
        text = ""

        cleaned = HTMLParser.clean_text(text)

        assert cleaned == ""

    def test_clean_text_whitespace_only(self):
        """Test cleaning whitespace-only text."""
        text = "     \n\n\t\t   "

        cleaned = HTMLParser.clean_text(text)

        assert cleaned == ""

    def test_clean_text_zero_width_chars(self):
        """Test removing zero-width characters."""
        text = "Text\u200bwith\u200czero\u200dwidth\ufeffchars"

        cleaned = HTMLParser.clean_text(text)

        assert "\u200b" not in cleaned
        assert "\u200c" not in cleaned
        assert "\u200d" not in cleaned
        assert "\ufeff" not in cleaned
