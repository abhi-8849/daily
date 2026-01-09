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

    Contains articles with title, author, publisher, summary, and URL.
    Articles are grouped by investment category only.
    """

    model_config = ConfigDict(
        validate_assignment=True,
        json_schema_extra={
            "examples": [
                {
                    "date": "2026-01-08T19:06:00",
                    "articles_by_category": {
                        "Stock Market": [],
                        "Cryptocurrency": []
                    },
                    "total_articles": 15,
                    "metadata": {
                        "pipeline_version": "1.0",
                        "total_duration": 120.5
                    }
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
        description="Articles grouped by investment category"
    )
    total_articles: int = Field(
        default=0,
        ge=0,
        description="Total articles in newsletter"
    )
    metadata: dict = Field(
        default_factory=dict,
        description="Pipeline execution metadata"
    )

    @field_validator("articles_by_category")
    @classmethod
    def validate_categories(cls, v: dict[str, list[Article]]) -> dict[str, list[Article]]:
        if not v:
            return v

        from daily.config.categories import is_investment_category

        for category in v.keys():
            if not is_investment_category(category):
                raise ValueError(
                    f"Invalid category '{category}'. Only investment categories allowed."
                )

        return v

    @property
    def category_count(self) -> int:
        return len(self.articles_by_category)

    @property
    def article_count(self) -> int:
        return sum(len(articles) for articles in self.articles_by_category.values())

    def add_article(self, article: Article) -> None:
        if not article.category:
            raise ValueError("Cannot add article without category")
        if not article.title:
            raise ValueError("Cannot add article without title")
        if not article.summary:
            raise ValueError("Cannot add article without summary")
        if not article.url:
            raise ValueError("Cannot add article without URL")

        if article.category not in self.articles_by_category:
            self.articles_by_category[article.category] = []

        self.articles_by_category[article.category].append(article)
        self.total_articles += 1

    def get_category_articles(self, category: str) -> list[Article]:
        return self.articles_by_category.get(category, [])

    def get_categories(self) -> list[str]:
        return sorted(self.articles_by_category.keys())

    @classmethod
    def from_articles(
        cls,
        articles: list[Article],
        metadata: dict | None = None
    ) -> "Newsletter":
        newsletter = cls(
            date=datetime.now(),
            total_articles=len(articles),
            metadata=metadata or {}
        )

        for article in articles:
            if article.category and article.summary:
                newsletter.add_article(article)

        return newsletter

    def to_dict(self) -> dict:
        return {
            "date": self.date.isoformat(),
            "total_articles": self.total_articles,
            "category_count": self.category_count,
            "categories": self.get_categories(),
            "articles_by_category": {
                category: [
                    {
                        "title": article.title,
                        "author": article.author,
                        "publisher": article.publisher,
                        "summary": article.summary,
                        "url": article.url
                    }
                    for article in articles
                ]
                for category, articles in self.articles_by_category.items()
            },
            "metadata": self.metadata
        }
