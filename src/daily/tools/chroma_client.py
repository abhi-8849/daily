"""
ChromaDB client for semantic deduplication of article descriptions.

This module handles:
- Vector database initialization
- Storing article descriptions as embeddings
- Semantic similarity search for duplicate detection

Path: src/daily/tools/chroma_client.py
"""

import hashlib
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions

from daily.config.settings import settings
from daily.models.article import Article
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class ChromaClient:
    """
    Client for semantic deduplication using ChromaDB.

    This class manages article embeddings and detects duplicates
    by comparing description similarity across publications.

    Example:
        >>> client = ChromaClient()
        >>> is_dup, metadata = client.is_duplicate(article.description)
        >>> if not is_dup:
        ...     client.store_article(article)
    """

    def __init__(self):
        """
        Initialize ChromaDB client and collection.

        Creates:
        - Persistent ChromaDB instance at configured path
        - Collection with sentence transformer embeddings
        - Embedding function using all-MiniLM-L6-v2
        """

        logger.info("Initializing ChromaDB client...")

        # Step 1: Ensure storage directory exists
        storage_path = Path(settings.chromadb_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        logger.debug(f"ChromaDB storage path: {storage_path}")

        # Step 2: Create persistent ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(storage_path),
            settings=ChromaSettings(
                anonymized_telemetry=False,  # Disable analytics
                allow_reset=True              # Allow collection reset (dev mode)
            )
        )

        # Step 3: Create embedding function
        self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.chromadb_embedding_model
        )
        logger.info(f"Using embedding model: {settings.chromadb_embedding_model}")

        # Step 4: Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=settings.chromadb_collection_name,
            embedding_function=self.embedding_function, # type: ignore
            metadata={"description": "Investment articles for deduplication"}
        )

        # Log collection info
        count = self.collection.count()
        logger.info(
            f"Collection '{settings.chromadb_collection_name}' ready ({count} articles)"
        )


    def is_duplicate(self, description: str) -> tuple[bool, dict | None]:
        """
        Check if description is semantically similar to existing articles.

        Args:
            description: Article description text

        Returns:
            (is_duplicate, existing_metadata) tuple
            - is_duplicate: True if similarity >= threshold
            - existing_metadata: Dict with url, publisher, etc. (or None)

        Example:
            >>> is_dup, meta = client.is_duplicate("Apple launches new AI chip")
            >>> if is_dup:
            ...     print(f"Similar to: {meta['url']}")
        """

        # Step 1: Check if collection is empty
        if self.collection.count() == 0:
            logger.debug("Collection empty, not a duplicate")
            return False, None

        # Step 2: Query for most similar article
        results = self.collection.query(
            query_texts=[description],
            n_results=1,  # Only need closest match
            include=['distances', 'metadatas', 'documents']
        )

        # Step 3: Check if any results returned
        if not results['ids'][0]:  # Empty result
            logger.debug("No similar articles found")
            return False, None

        # Step 4: Convert distance to similarity score
        # ChromaDB returns "distance" (lower = more similar)
        # We convert to "similarity" (higher = more similar)
        distance = results['distances'][0][0]
        similarity = 1 - distance  # Convert to similarity (0-1 range)

        # Step 5: Get existing article metadata
        existing_metadata = results['metadatas'][0][0]
        existing_url = existing_metadata.get('url', 'unknown')
        existing_publisher = existing_metadata.get('publisher', 'unknown')

        # Step 6: Compare against threshold
        threshold = settings.chromadb_similarity_threshold

        if similarity >= threshold:
            # DUPLICATE FOUND!
            logger.info(f"⚠️  Duplicate detected (similarity: {similarity:.3f})")
            logger.info(f"   Similar to: {existing_url}")
            logger.info(f"   Publisher: {existing_publisher}")
            return True, existing_metadata
        else:
            # Unique article
            logger.debug(f"Unique article (highest similarity: {similarity:.3f})")
            return False, None


    def store_article(self, article: Article) -> None:
        """
        Store article description and metadata in ChromaDB.

        Args:
            article: Article object with description, url, category, etc.

        Raises:
            ValueError: If article is missing required fields

        Example:
            >>> client.store_article(article)
            >>> # Article now stored, future duplicates will be detected
        """

        # Step 1: Validate required fields
        if not article.url:
            raise ValueError("Article must have a URL")
        if not article.description:
            raise ValueError("Article must have a description")


        # Step 2: Generate unique ID from URL
        article_id = self._generate_id(article.url)


        # Step 3: Prepare metadata (only fields we need for deduplication)
        metadata = {
            "url": article.url,
            "publisher": article.publisher or "unknown",
            "category": article.category or "unknown",
            "subcategory": article.subcategory or "unknown",
            "date": article.date.isoformat() if article.date else "unknown"
        }

        # Step 4: Store in ChromaDB
        try:
            self.collection.add(
                ids=[article_id],
                documents=[article.description],
                metadatas=[metadata]
            )
            logger.info(f"✅ Stored article: {article.url[:60]}...")
            logger.debug(f"   Category: {metadata['category']}")
            logger.debug(f"   Publisher: {metadata['publisher']}")

        except Exception as e:
            # Handle duplicate ID (article already stored)
            if "already exists" in str(e).lower():
                logger.warning(f"⚠️  Article already in database: {article.url[:60]}...")
            else:
                logger.error(f"❌ Failed to store article: {e}")
                raise


    def _generate_id(self, url: str) -> str:
        """
        Generate unique ID from URL using SHA256 hash.

        Creates deterministic IDs - same URL always produces same hash.

        Args:
            url: Article URL

        Returns:
            Hex string (64 characters)

        Example:
            >>> client._generate_id("https://example.com/article")
            'a3f5d8b2c7e4f1a9b6d3e8c5f2a7b4d1e9c6f3a0b7d4e1f8c5a2b9d6e3f0a7b4'
        """

        # Step 1: Encode URL to bytes
        url_bytes = url.encode('utf-8')

        # Step 2: Create SHA256 hash
        hash_object = hashlib.sha256(url_bytes)

        # Step 3: Convert to hexadecimal string
        hash_hex = hash_object.hexdigest()

        return hash_hex
