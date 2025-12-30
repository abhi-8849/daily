"""
Newsletter data model for email generation.

Path: src/daily/models/newsletter.py
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from daily.models.article import Article


class Newsletter(BaseModel):
    """
    Newsletter structure with articles grouped by category.

    Attributes:
        date: Newsletter generation date
        articles_by_category: Articles grouped by LLM-assigned category
        total_articles: Total article count
        failed_articles: Count of failed extractions

    Examples:
        >>> newsletter = Newsletter(
        ...     date=datetime.now(),
        ...     articles_by_category={
        ...         "Finance & Markets": [article1, article2],
        ...         "Politics": [article3]
        ...     },
        ...     total_articles=10,
        ...     failed_articles=2
        ... )
        >>> newsletter.success_rate
        0.8
    """

    model_config = ConfigDict(
        validate_assignment=True,
        json_schema_extra={
            "examples": [
                {
                    "date": "2025-12-27T07:00:00",
                    "articles_by_category": {
                        "Finance & Markets": [],
                        "Politics": []
                    },
                    "total_articles": 15,
                    "failed_articles": 3
                }
            ]
        }
    )

    date: datetime = Field(
        default_factory=datetime.now,
        description="Newsletter generation timestamp"
    )
    articles_by_category: dict[str, list[Article]] = Field(
        default_factory=dict,
        description="Articles grouped by category"
    )
    total_articles: int = Field(
        default=0,
        ge=0,
        description="Total articles processed"
    )
    failed_articles: int = Field(
        default=0,
        ge=0,
        description="Failed extraction count"
    )

    @field_validator("articles_by_category")
    @classmethod
    def validate_categories(cls, v: dict[str, list[Article]]) -> dict[str, list[Article]]:
        """
        Validate category structure.

        Args:
            v: Articles grouped by category

        Returns:
            Validated dictionary

        Raises:
            ValueError: If empty or invalid structure
        """
        if not v:
            return v

        # Check all keys are valid categories
        from daily.config.settings import settings
        allowed = settings.article_categories

        for category in v.keys():
            if category not in allowed:
                raise ValueError(
                    f"Invalid category '{category}'. Allowed: {allowed}"
                )

        return v

    @property
    def success_rate(self) -> float:
        """
        Calculate article extraction success rate.

        Returns:
            Success rate (0.0 - 1.0)

        Examples:
            >>> newsletter.total_articles = 10
            >>> newsletter.failed_articles = 2
            >>> newsletter.success_rate
            0.8
        """
        if self.total_articles == 0:
            return 0.0
        successful = self.total_articles - self.failed_articles
        return successful / self.total_articles

    @property
    def article_count(self) -> int:
        """
        Get total successfully categorized articles.

        Returns:
            Count of articles in all categories

        Examples:
            >>> len(newsletter.articles_by_category["Finance & Markets"])
            5
            >>> newsletter.article_count
            5
        """
        return sum(len(articles) for articles in self.articles_by_category.values())

    def add_article(self, article: Article) -> None:
        """
        Add article to appropriate category.

        Args:
            article: Article with assigned category

        Raises:
            ValueError: If article has no category assigned

        Examples:
            >>> article = Article(category="Finance & Markets", ...)
            >>> newsletter.add_article(article)
            >>> "Finance & Markets" in newsletter.articles_by_category
            True
        """
        if not article.category:
            raise ValueError("Cannot add article without category")

        if article.category not in self.articles_by_category:
            self.articles_by_category[article.category] = []

        self.articles_by_category[article.category].append(article)
