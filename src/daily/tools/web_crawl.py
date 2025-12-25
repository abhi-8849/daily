"""
Web crawling tool for fetching HTML content from URLs.

Path: src/daily/tools/web_crawl.py
"""

import time

import requests
from requests.exceptions import RequestException, Timeout

from daily.tools.base_tool import BaseTool, ToolResult

class WebCrawlTool(BaseTool):
    """
    Tool for fetching HTML content from web URLs.

    Uses HTTP GET requests to download web page content.
    Handles timeouts, connection errors, and HTTP errors.

    Example:
        >>> tool = WebCrawlTool()
        >>> result = tool.execute(url="https://example.com")
        >>> if result.success:
        ...     print(f"Fetched {len(result.data)} bytes")
        ... else:
        ...     print(f"Error: {result.error}")
    """

    @property
    def name(self) -> str:
        """
        Get tool name.

        Returns:
            Tool identifier string.

        Example:
            >>> tool = WebCrawlTool()
            >>> tool.name
            'web_crawl'
        """
        return "web_crawl"


    @property
    def description(self) -> str:
        """
        Get tool description.

        Returns:
            Human-readable description of tool purpose.

        Example:
            >>> tool = WebCrawlTool()
            >>> print(tool.description)
            Fetches content from web URLs using HTTP requests
        """
        return "Fetches content from web URLs using HTTP requests"

    def execute(self, url: str, timeout: int = 30) -> ToolResult:
        """
        Fetch HTML content from given URL.

        Makes HTTP GET request and returns the response content.
        Handles various failure scenarios gracefully.

        Args:
            url: Target URL to fetch content from.
            timeout: Request timeout in seconds (default 30).

        Returns:
            ToolResult with success status and HTML content or error.

        Raises:
            None: All exceptions caught and returned in ToolResult.

        Example:
            >>> tool = WebCrawlTool()
            >>> result = tool.execute(
            ...     url="https://example.com",
            ...     timeout=10
            ... )
            >>> result.success
            True
            >>> "html" in result.data.lower()
            True
        """

        start_time = time.time()

        try:
            # Set headers to mimic browser request
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            }

            # Make HHTP GET request
            response = requests.get(
                url = url,
                headers = headers,
                timeout = timeout,
                allow_redirects = True,
            )

            # Raise exception for bad status codes (4xx, 5xx)
            response.raise_for_status()

            # Calculate the execution time
            execution_time = time.time() - start_time

            # Return success result
            return ToolResult(
                success = True,
                data = response.text,
                error = None
            )

        except Timeout:
            # Request took too long
            execution_time = time.time() - start_time
            return ToolResult(
                success = False,
                data = None,
                error = f"Request timeout after {timeout} seconds"
            )

        except RequestException as e:
            # Network error, 404, 500, etc
            execution_time = time.time() - start_time
            return ToolResult(
                success = False,
                data = None,
                error = f"Request failed: {str(e)}"
            )

        except Exception as e:
            # Unexpected error
            execution_time = time.time() - start_time
            return ToolResult(
                success = False,
                data = None,
                error = f"Unexpected error: {str(e)}"
            )
