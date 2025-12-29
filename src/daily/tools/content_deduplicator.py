"""
Smart cross-paper deduplication.

Path: src/daily/tools/content_deduplicator.py
"""

import hashlib
import re
from collections import Counter

from daily.models.article import Article
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)

TOP_STOPWORDS = {
    'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i',
    'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at',
    'this', 'but', 'his', 'by', 'from', 'they', 'she', 'or', 'an', 'will',
    'my', 'one', 'all', 'would', 'there', 'their', 'what', 'so', 'up', 'out',
    'if', 'about', 'who', 'get', 'which', 'go', 'me', 'when',
    'can', 'said', 'was', 'were', 'her', 'use', 'than', 'could',
    'him', 'into', 'time', 'only', 'your', 'see', 'more', 'been'
}

class ContentDeduplicator(BaseTool):
    """
    Cross-paper deduplication using semantic fingerprint + keyword overlap.

    Detects rewritten stories across different publications.
    """
    def __init__(self):
        self._semantic_fps : set[str] = set()
        self._keyword_fps: set[str] = set()
        self._stats : dict[str, int] = {}

    @property
    def name(self) -> str:
        return "content_deduplicator"

    @property
    def description(self) -> str:
        return "Semantic deduplication for cross-publication stories"

    def execute(self, article: Article) -> ToolResult:
        try:
            semantic_fp = self._semantic_fingerprint(article)
            if semantic_fp in self._semantic_fps:
                self._stats["semantic"] = self._stats.get("semantic", 0) + 1
                logger.info(f"SEMANTIC DUPE: {article.title[:50]}...")
                return ToolResult(
                    success=True,
                    error=None,
                    data={"is_duplicate": True, "reason": "semantic_similar"}
                )

            keyword_fp = self._keyword_fingerprint(article)
            if keyword_fp in self._keyword_fps:
                self._stats["keywords"] = self._stats.get("keywords", 0) + 1
                logger.info(f"KEYWORD DUPE: {article.title[:50]}...")
                return ToolResult(
                    success=True,
                    data={"is_duplicate": False, "reason": "unique"},
                    error=None
                )

            self._semantic_fps.add(semantic_fp)
            self._keyword_fps.add(keyword_fp)
            logger.debug(f"NEW Article: {article.title[:50]}...")

            article.content_hash = semantic_fp
            return ToolResult(
                success=True,
                data={"is_duplicate": False, "reason": "unique"},
                error=None
            )

        except Exception as e:
            logger.error(f"Dedup error: {e}")
            return ToolResult(success=False, data=None, error=str(e))


    @staticmethod
    def _semantic_fingerprint(article: Article) -> str:
        """
        Top keywords from title + first 2000 chars.
        """
        title_words = ContentDeduplicator._get_top_keywords(article.title, 10)
        content_words = ContentDeduplicator._get_top_keywords(article.content[:2500], 25)
        data = f"{title_words}|{content_words}"
        return hashlib.sha256(data.encode()).hexdigest()


    @staticmethod
    def _keyword_fingerprint(article: Article) -> str:
        """
        Top 30 keywords from content only.
        """
        return ContentDeduplicator._get_top_keywords(article.content[:2500], 25)

    @staticmethod
    def _get_top_keywords(text: str, top_n: int) -> str:
        """
        Extract top meaningful keywords.
        """
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        words = [w for w in words if w not in TOP_STOPWORDS]
        return ' '.join([w for w, _ in Counter(words).most_common(top_n)])

    def get_stats(self) -> dict[str, int | float]:
        """
        Deduplication statistics.
        """
        return {
            **self._stats,
            "total_unique": len(self._semantic_fps),
            "duplicate_rate": sum(self._stats.values()) / max(len(self._semantic_fps), 1)
        }

    def reset(self) -> None:
        """
        Reset all fingerprints.
        """
        self._semantic_fps.clear()
        self._keyword_fps.clear()
        self._stats.clear()



