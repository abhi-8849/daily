"""
Article data model for news content.

Path: src/daily/models/article.py
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class Article(BaseModel):
    """Structured news article data."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True
    )

    title: str = Field(..., description="Article title")
    content: str = Field(..., description="Clean article text")
    url: str = Field(..., description="Source URL")
    date: Optional[str] = Field(None, description="Publication date")
    author: Optional[str] = Field(None, description="Article author")
