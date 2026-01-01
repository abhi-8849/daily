"""
Article data model for news content.

Path: src/daily/models/article.py
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Article(BaseModel):
    """
    Structured news article data from various publications.

    Attributes:
        title: Article headline
        short_desc: 1 liner short desc
        description: Article description
        content: Extracted article text
        publisher: Article Publisher (e.g. Financial Epxress)
        url: Direct story URL
        date: Publication date (ISO format)
        author: Article author (optional)
        category: LLM-assigned category
        summary: LLM-generated summary (50-200 words)
        confidence: LLM confidence score for category (0.0-1.0)
        content_hash: SHA256 hash for deduplication

    Examples:
        >>> article = Article(
        ...     title="RBI hikes repo rate",
        ...     content="Full article text...",
        ...     url="https://www.toi.com/stories/newspaper/...",
        ...     date="2025-12-27T00:00:00"
        ... )
    """

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        json_schema_extra={
            "examples": [
                {
                    "title": "Markets surge on policy clarity",
                    "short_desc": "1 liner short desc",
                    "description": "Article description, what it is about",
                    "content": "Indian stock markets reached...",
                    "url": "https://www.toi.com/stories/newspaper/21219/...",
                    "date": "2025-12-27T00:00:00",
                    "author": "John Doe",
                    "category": "Finance & Markets",
                    "summary": "Markets rallied 2% following...",
                    "confidence": 0.92,
                    "content_hash": "a3f5d..."
                }
            ]
        }
    )

    # Core fields (always present at extraction)
    title: str = Field(
        ...,
        min_length=4,
        max_length=500,
        description="Article headline"
    )
    short_desc: str | None = Field(
        default=None,
        max_length=500,
        description="Short description/excerpt"
    )
    description: str = Field(
        min_length=10,
        description="Artcile description what is it about"
    )
    content: str = Field(
        ...,
        min_length=50,
        description="Full article text"
    )
    url: str = Field(
        ...,
        description="Direct newspaper story URL"
    )

    date: datetime | None = Field(
        default=None,
        description="Publication date"
    )
    author: str | None = Field(
        default=None,
        max_length=200,
        description="Article author"
    )

    # LLM-enriched fields (populated by agent)
    category: str | None = Field(
        default=None,
        description="LLM-assigned category"
    )
    summary: str | None = Field(
        default=None,
        min_length=50,
        max_length=3500,
        description="LLM-generated summary"
    )
    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Category confidence score"
    )

    # Deduplication
    content_hash: str | None = Field(
        default=None,
        pattern=r"^[a-f0-9]{64}$",
        description="SHA256 hash of title + first 100 chars"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """
        Validate and clean article title.

        Args:
            v: Raw title string

        Returns:
            Cleaned title

        Raises:
            ValueError: If title is empty after stripping
        """
        stripped = v.strip()
        if not stripped:
            raise ValueError("Title cannot be empty")
        return stripped

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        """
        Validate article content length.

        Args:
            v: Article content

        Returns:
            Validated content

        Raises:
            ValueError: If content too short
        """
        if len(v) < 50:
            raise ValueError(
                f"Content too short ({len(v)} chars). Minimum 50 chars."
            )
        return v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        """
        Validate category against allowed list.

        Args:
            v: Category string

        Returns:
            Validated category or None

        Raises:
            ValueError: If category not in allowed list
        """
        if v is None:
            return None

        # Import here to avoid circular dependency
        from daily.config.settings import settings

        allowed = settings.article_categories
        if v not in allowed:
            raise ValueError(
                f"Category '{v}' not in allowed list: {allowed}"
            )
        return v
