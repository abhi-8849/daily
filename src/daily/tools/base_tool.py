"""
Base tool class for all agent tools.

Path: src/daily/tools/base_tool.py
"""

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolResult(BaseModel):
    """
    Standardized tool execution result.

    Attributes:
        success: Wheteher tool execution succeeded.
        data: Result data from tool execution.
        error: Error message if execution being failed.
    """

    model_config = ConfigDict(
        validate_assignment = True
    )

    success: bool = Field(
        description = "Execution success status"
    )

    data: Any | None = Field(
        default = None,
        description = "Tool output data"
    )

    error: str | None = Field(
        default = None,
        description = "Error message if failed"
    )


class BaseTool(ABC):
    """
    Abstract base class for all agent tools.

    All tools must inherit from this class. Every tool must implement:
    - name: Unique tool identifier
    - description: What the tool does
    - execute(): Main tool logic
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Get unique tool identifier.

        Returns:
            Tool name (lowercase, no spaces).

        Examples:
            >>> tool.name
            'web_crawl'
        """
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """
        Get clear description of what the tool does.

        Returns:
            Tool description for agent understanding.

        Examples:
            >>> tool.description
            'Fetches HTML content from URLs'
        """
        pass

    @abstractmethod
    def execute(self, **kwargs: Any) -> ToolResult:
        """
        Execute the tool with given inputs.

        Args:
            **kwargs: Tool-specific input parameters.

        Returns:
            ToolResult with success status and data.

        Raises:
            NotImplementedError: Must be implemented by subclass.

        Example:
            result = tool.execute(expression="2 + 2")
            print(result.result)  # 4
        """
        pass

    def __str__(self) -> str:
        """Return string representation."""
        return f"{self.name}: {self.description}"

    def __repr__(self) -> str:
        """Return detailed representation."""
        return f"<{self.__class__.__name__}(name='{self.name}')>"
