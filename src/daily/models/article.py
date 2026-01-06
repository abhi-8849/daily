"""
Article data model for news content.

Path: src/daily/models/article.py
"""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

from daily.config.categories import INVESTMENT_CATEGORIES, GENERAL_CATEGORIES

class Article(BaseModel):
    """
    Structured news article data from various publications.

    Attributes:
        title: Article headline
        short_desc: 1 liner short description
        description: Article description
        content: Extracted article text
        publisher: Article Publisher (e.g. Financial Express)
        url: Direct story URL
        date: Publication date (ISO format)
        author: Article author (optional)
        category: Main category (e.g., "Artificial Intelligence & Machine Learning")
        subcategory: Specific subcategory (e.g., "Generative AI & LLMs")
        category_reason: Reasoning behind chosing specifc category
        summary: LLM-generated summary
        confidence: LLM confidence score for category (0.0-1.0)
        content_hash: SHA256 hash for deduplication
    """

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        json_schema_extra={
            "examples": [{
                "title": "OpenAI launches GPT-5",
                "short_desc": "Major AI breakthrough announced",
                "description": "OpenAI announces GPT-5 with reasoning capabilities...",
                "content": "Full article text...",
                "url": "https://example.com/article",
                "date": "2026-01-05T00:00:00",
                "author": "Jane Smith",
                "category": "Artificial Intelligence & Machine Learning",
                "subcategory": "Generative AI & LLMs",
                "category_reason": "Article discusses ChatGPT and language model advancements",
                "summary": "OpenAI released GPT-5...",
                "confidence": 0.95,
                "content_hash": "a3f5d..."
            }]
        }
    )

    title: str | None = Field(
        default=None,
        min_length=4,
        max_length=500,
        description="Article headline"
    )
    short_desc: str | None = Field(default=None, max_length=500, description="Short description")
    description: str = Field(min_length=10, description="Article description")

    content: str | None = Field(
        default=None,
        min_length=50,
        description="Full article text (extracted later)"
    )

    url: str = Field(..., description="Direct newspaper story URL")
    date: datetime | None = Field(default=None, description="Publication date")
    author: str | None = Field(default=None, max_length=200, description="Article author")

    # LLM-enriched fields
    category: str | None = Field(
        default=None,
        description="Main category (e.g., 'Artificial Intelligence & Machine Learning')"
    )
    subcategory: str | None = Field(
        default=None,
        description="Specific subcategory (e.g., 'Generative AI & LLMs')"
    )
    category_reason: str | None = Field(
        default=None,
        description="Reasoning behind chosing specifc category"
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
        description="SHA256 hash"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str | None) -> str | None:
        """Validate and clean article title."""
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            return None
        return stripped

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str | None) -> str | None:
        """Validate article content length if provided."""
        if v is None:
            return None
        if len(v) < 50:
            raise ValueError(f"Content too short ({len(v)} chars). Minimum 50 chars.")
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

        allowed_categories = list(INVESTMENT_CATEGORIES.keys()) + list(GENERAL_CATEGORIES.keys())

        if v not in allowed_categories:
            raise ValueError(
                f"Category '{v}' not in allowed list. Must be one of: {allowed_categories}"
            )
        return v

    @field_validator("subcategory")
    @classmethod
    def validate_subcategory(cls, v: str | None) -> str | None:
        """
        Validate subcategory against allowed list.

        Args:
            v: Subcategory string

        Returns:
            Validated subcategory or None
        """
        if v is None:
            return None

        # Collect all subcategories
        all_subcategories = []
        for subs in INVESTMENT_CATEGORIES.values():
            all_subcategories.extend(subs)
        for subs in GENERAL_CATEGORIES.values():
            all_subcategories.extend(subs)

        if v not in all_subcategories:
            raise ValueError(
                f"Subcategory '{v}' not in allowed list"
            )
        return v
