"""
RDB Client - SQLite Database for Articles and Summaries

Path: daily/tools/rdb_client.py
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from daily.config.settings import settings
from daily.models.article import Article
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class RDBClient:
    """
    SQLite database client for storing articles and summaries.

    Schema:
    - articles: Core article metadata
    - summaries: Investment summaries (1-to-1 with articles)

    Example:
        >>> rdb = RDBClient()
        >>> rdb.store_article(article)
        >>> results = rdb.get_articles_by_category("Stock Market")
    """

    def __init__(self, db_path: str = "data/newsletter.db"):
        """
        Initialize SQLite database.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path

        # Ensure data directory exists
        Path(db_path).parent.mkdir(exist_ok=True)

        # Initialize database
        self._init_db()
        logger.info(f"RDB client initialized: {db_path}")

    def _init_db(self) -> None:
        """Create tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Articles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                author TEXT,
                publisher TEXT,
                category TEXT,
                subcategory TEXT,
                confidence REAL,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Summaries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL,
                summary TEXT NOT NULL,
                word_count INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
            )
        """)

        # Create indexes for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_category
            ON articles(category)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_created_at
            ON articles(created_at)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_url
            ON articles(url)
        """)

        conn.commit()
        conn.close()

        logger.debug("Database tables initialized")

    def store_article(self, article: Article) -> int:
        """
        Store article and summary in database.

        Args:
            article: Article object with metadata and summary

        Returns:
            Article ID in database
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Insert article
            cursor.execute("""
                INSERT OR REPLACE INTO articles
                (url, title, description, author, publisher, category, subcategory,
                 confidence, content, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article.url,
                article.title,
                article.description,
                article.author,
                article.publisher,
                article.category,
                article.subcategory,
                article.confidence,
                article.content,
                datetime.now()
            ))

            article_id = cursor.lastrowid

            # Insert summary if exists
            if article.summary:
                word_count = len(article.summary.split())

                cursor.execute("""
                    INSERT INTO summaries (article_id, summary, word_count)
                    VALUES (?, ?, ?)
                """, (article_id, article.summary, word_count))

            conn.commit()
            logger.debug(f"Stored article: {article.url} (ID: {article_id})")
            return article_id

        except sqlite3.IntegrityError as e:
            logger.warning(f"Duplicate article URL: {article.url}")
            # Get existing ID
            cursor.execute("SELECT id FROM articles WHERE url = ?", (article.url,))
            result = cursor.fetchone()
            return result[0] if result else -1

        except Exception as e:
            logger.error(f"Failed to store article {article.url}: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def store_articles_bulk(self, articles: List[Article]) -> int:
        """
        Store multiple articles in bulk.

        Args:
            articles: List of Article objects

        Returns:
            Number of articles stored
        """
        stored_count = 0

        for article in articles:
            try:
                self.store_article(article)
                stored_count += 1
            except Exception as e:
                logger.error(f"Bulk store failed for {article.url}: {e}")

        logger.info(f"Bulk stored {stored_count}/{len(articles)} articles")
        return stored_count

    def get_article_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve article by URL.

        Args:
            url: Article URL

        Returns:
            Article dict with summary or None
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                a.*,
                s.summary,
                s.word_count
            FROM articles a
            LEFT JOIN summaries s ON a.id = s.article_id
            WHERE a.url = ?
        """, (url,))

        row = cursor.fetchone()
        conn.close()

        return dict(row) if row else None

    def get_articles_by_category(self, category: str, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get articles by category.

        Args:
            category: Article category
            limit: Max number of articles

        Returns:
            List of article dicts
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                a.*,
                s.summary,
                s.word_count
            FROM articles a
            LEFT JOIN summaries s ON a.id = s.article_id
            WHERE a.category = ?
            ORDER BY a.created_at DESC
            LIMIT ?
        """, (category, limit))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def get_recent_articles(self, days: int = 7, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recent articles.

        Args:
            days: Number of days to look back
            limit: Max number of articles

        Returns:
            List of article dicts
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                a.*,
                s.summary,
                s.word_count
            FROM articles a
            LEFT JOIN summaries s ON a.id = s.article_id
            WHERE a.created_at >= datetime('now', '-' || ? || ' days')
            ORDER BY a.created_at DESC
            LIMIT ?
        """, (days, limit))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dict with article counts and categories
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total articles
        cursor.execute("SELECT COUNT(*) FROM articles")
        total_articles = cursor.fetchone()[0]

        # Total summaries
        cursor.execute("SELECT COUNT(*) FROM summaries")
        total_summaries = cursor.fetchone()[0]

        # Articles by category
        cursor.execute("""
            SELECT category, COUNT(*) as count
            FROM articles
            GROUP BY category
            ORDER BY count DESC
        """)
        by_category = {row[0]: row[1] for row in cursor.fetchall()}

        # Recent articles (last 7 days)
        cursor.execute("""
            SELECT COUNT(*) FROM articles
            WHERE created_at >= datetime('now', '-7 days')
        """)
        recent_count = cursor.fetchone()[0]

        conn.close()

        return {
            'total_articles': total_articles,
            'total_summaries': total_summaries,
            'by_category': by_category,
            'recent_7_days': recent_count
        }

    def article_exists(self, url: str) -> bool:
        """
        Check if article exists in database.

        Args:
            url: Article URL

        Returns:
            True if exists, False otherwise
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT 1 FROM articles WHERE url = ? LIMIT 1", (url,))
        exists = cursor.fetchone() is not None

        conn.close()
        return exists

    def delete_article(self, url: str) -> bool:
        """
        Delete article and its summary.

        Args:
            url: Article URL

        Returns:
            True if deleted, False if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM articles WHERE url = ?", (url,))
        deleted = cursor.rowcount > 0

        conn.commit()
        conn.close()

        if deleted:
            logger.info(f"Deleted article: {url}")

        return deleted

    def clear_all(self) -> None:
        """Clear all data from database (use with caution)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM summaries")
        cursor.execute("DELETE FROM articles")

        conn.commit()
        conn.close()

        logger.warning("Cleared all data from database")

    def close(self) -> None:
        """Close database connection (no-op for SQLite, but kept for interface consistency)."""
        logger.debug("RDB client closed")
