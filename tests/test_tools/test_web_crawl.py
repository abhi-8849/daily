"""
Unit tests for WebCrawlTool.

Path: tests/test_tools/test_web_crawl.py
"""

from unittest.mock import Mock, patch

from requests.exceptions import RequestException, Timeout

from daily.tools.web_crawl import WebCrawlTool


class TestWebCrawlTool:
    """Test suite for WebCrawlTool."""

    def test_tool_name(self):
        """
        Test that tool name is correct.

        Example:
            >>> tool = WebCrawlTool()
            >>> assert tool.name == "web_crawl"
        """
        tool = WebCrawlTool()
        assert tool.name == "web_crawl"

    def test_tool_description(self):
        """
        Test that tool has description.

        Example:
            >>> tool = WebCrawlTool()
            >>> assert len(tool.description) > 0
        """
        tool = WebCrawlTool()
        assert isinstance(tool.description, str)
        assert len(tool.description) > 0
        assert "fetches" in tool.description.lower()

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_success(self, mock_get):
        """
        Test successful web page fetch.

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(url="https://example.com")
            >>> assert result.success is True
        """
        # Step 1: Create fake response
        # Create mock response object
        mock_response = Mock()
        mock_response.text = "<html><body>Test</body></html>"
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock()

        # Step 2: Tell mock what to return
        # Configure mock to return our response
        mock_get.return_value = mock_response

        # Step 3: Run the real code
        # Execute tool
        tool = WebCrawlTool()
        result = tool.execute(url="https://example.com")

        # Step 4: Verify it worked
        # Verify success
        assert result.success is True
        assert result.data == "<html><body>Test</body></html>"
        assert result.error is None

        # Verify requests.get was called
        mock_get.assert_called_once()

        # Check call arguments
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["timeout"] == 30
        assert call_kwargs["allow_redirects"] is True
        assert "User-Agent" in call_kwargs["headers"]

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_with_custom_timeout(self, mock_get):
        """
        Test that custom timeout is passed to requests.

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(
            ...     url="https://example.com",
            ...     timeout=10
            ... )
        """
        # Create mock response
        mock_response = Mock()
        mock_response.text = "<html>Test</html>"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        # Execute with custom timeout
        tool = WebCrawlTool()
        result = tool.execute(url="https://example.com", timeout=10)

        # Verify timeout was used
        assert result.success is True
        call_args = mock_get.call_args
        assert call_args.kwargs["timeout"] == 10

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_timeout_error(self, mock_get):
        """
        Test handling of request timeout.

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(url="https://slow-site.com")
            >>> assert result.success is False
            >>> assert "timeout" in result.error.lower()
        """
        # Configure mock to raise Timeout
        mock_get.side_effect = Timeout("Connection timeout")

        # Execute tool
        tool = WebCrawlTool()
        result = tool.execute(url="https://slow-site.com", timeout=5)

        # Verify error handling
        assert result.success is False
        assert result.data is None
        assert result.error is not None
        assert "timeout" in result.error.lower()

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_request_exception(self, mock_get):
        """
        Test handling of general request errors.

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(url="https://broken.com")
            >>> assert result.success is False
        """
        # Configure mock to raise RequestException
        mock_get.side_effect = RequestException("Connection failed")

        # Execute tool
        tool = WebCrawlTool()
        result = tool.execute(url="https://broken.com")

        # Verify error handling
        assert result.success is False
        assert result.data is None
        assert result.error is not None
        assert "failed" in result.error.lower()

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_http_error(self, mock_get):
        """
        Test handling of HTTP errors (404, 500, etc.).

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(url="https://site.com/404")
            >>> assert result.success is False
        """
        # Create mock response with 404
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = (
            RequestException("404 Not Found")
        )
        mock_get.return_value = mock_response

        # Execute tool
        tool = WebCrawlTool()
        result = tool.execute(url="https://site.com/404")

        # Verify error handling
        assert result.success is False
        assert result.data is None
        assert result.error is not None

    @patch("daily.tools.web_crawl.requests.get")
    def test_execute_unexpected_error(self, mock_get):
        """
        Test handling of unexpected errors.

        Args:
            mock_get: Mocked requests.get function.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(url="https://site.com")
            >>> # Even unexpected errors are handled gracefully
        """
        # Configure mock to raise unexpected error
        mock_get.side_effect = ValueError("Unexpected error")

        # Execute tool
        tool = WebCrawlTool()
        result = tool.execute(url="https://site.com")

        # Verify error handling
        assert result.success is False
        assert result.data is None
        assert result.error is not None
        assert "unexpected" in result.error.lower()

    def test_tool_string_representation(self):
        """
        Test string representations of tool.

        Example:
            >>> tool = WebCrawlTool()
            >>> str(tool)
            'web_crawl: Fetches HTML content...'
        """
        tool = WebCrawlTool()

        # Test __str__
        str_repr = str(tool)
        assert "web_crawl" in str_repr

        # Test __repr__
        repr_str = repr(tool)
        assert "WebCrawlTool" in repr_str
        assert "web_crawl" in repr_str
