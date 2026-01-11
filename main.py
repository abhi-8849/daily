"""
Complete Newsletter Pipeline - Production Ready
Steps 1-9: Login → Extract → Categorize → Deduplicate → Content → Summarize → Save → Store in RDB

Path: main.py
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from daily.config.settings import settings
from daily.config.categories import is_investment_category, split_category
from daily.llm.model_selector import ModelSelector
from daily.models.article import Article
from daily.tools.llm_reasoner import LLMReasoner
from daily.tools.mag_navigator import PublicationNavigator
from daily.tools.content_extractor import ContentExtractor
from daily.tools.chroma_client import ChromaClient
from daily.tools.rdb_client import RDBClient
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class PipelineState:
    """Track pipeline execution state and metrics."""

    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.step_times = {}  # Track time for each step
        self.stats = {
            'extracted': 0,
            'investment': 0,
            'unique': 0,
            'content': 0,
            'summarized': 0,
            'stored_rdb': 0
        }
        self.failed_urls = []

    @property
    def duration(self) -> float:
        """Get total pipeline duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


class NewsletterPipeline:
    """
    Complete newsletter generation pipeline.

    Orchestrates 9 sequential steps:
    1. Login - Authenticate with publication
    2-3. Extract URLs - Navigate publications and get article links
    4. Categorize - Filter investment-related articles
    5. Deduplicate - Remove duplicate articles using ChromaDB
    6. Extract Content - Get full article text
    7. Summarize - Generate investment summaries
    8. Save Results - Store final articles to JSON
    9. Store in RDB - Save articles and summaries to relational database

    Example:
        >>> pipeline = NewsletterPipeline()
        >>> await pipeline.run()
    """

    def __init__(self):
        """Initialize pipeline - tools loaded lazily when needed."""
        logger.info("Initializing newsletter pipeline")

        # State tracking
        self.state = PipelineState()

        # Lazy-loaded tools (initialized only when needed)
        self._navigator: PublicationNavigator | None = None
        self._extractor: ContentExtractor | None = None
        self._chroma: ChromaClient | None = None
        self._reasoner: LLMReasoner | None = None
        self._model_selector: ModelSelector | None = None
        self._rdb: RDBClient | None = None

        logger.info("Pipeline initialized (lazy loading enabled)")

    @property
    def navigator(self) -> PublicationNavigator:
        """Lazy load navigator."""
        if self._navigator is None:
            logger.debug("Initializing PublicationNavigator")
            self._navigator = PublicationNavigator()
        return self._navigator

    @property
    def extractor(self) -> ContentExtractor:
        """Lazy load content extractor."""
        if self._extractor is None:
            logger.debug("Initializing ContentExtractor")
            self._extractor = ContentExtractor()
        return self._extractor

    @property
    def chroma(self) -> ChromaClient:
        """Lazy load ChromaDB client."""
        if self._chroma is None:
            logger.debug("Initializing ChromaClient")
            self._chroma = ChromaClient()
        return self._chroma

    @property
    def reasoner(self) -> LLMReasoner:
        """Lazy load LLM reasoner."""
        if self._reasoner is None:
            logger.debug("Initializing LLMReasoner")
            self._reasoner = LLMReasoner()
        return self._reasoner

    @property
    def model_selector(self) -> ModelSelector:
        """Lazy load model selector."""
        if self._model_selector is None:
            logger.debug("Initializing ModelSelector")
            self._model_selector = ModelSelector()
        return self._model_selector

    @property
    def rdb(self) -> RDBClient:
        """Lazy load RDB client."""
        if self._rdb is None:
            logger.debug("Initializing RDBClient")
            self._rdb = RDBClient()
        return self._rdb

    async def run(self) -> PipelineState:
        """
        Execute complete pipeline.

        Returns:
            PipelineState with execution metrics
        """
        self._print_header()
        self.state.start_time = datetime.now()

        try:
            # Execute pipeline steps sequentially
            await self.step_1_login()
            raw_articles = await self.step_2_3_extract_urls()
            investment_articles = await self.step_4_categorize(raw_articles)
            unique_articles = await self.step_5_deduplicate(investment_articles)
            content_articles = await self.step_6_extract_content(unique_articles)
            final_articles = await self.step_7_summarize(content_articles)
            await self.step_8_save_results(final_articles)
            await self.step_9_store_rdb(final_articles)

            # Finalize
            self.state.end_time = datetime.now()
            self._print_summary()

            logger.info(f"Pipeline completed in {self.state.duration:.1f}s")
            return self.state

        except KeyboardInterrupt:
            logger.warning("Pipeline interrupted by user")
            print("\n⏹️  Pipeline interrupted by user")
        except Exception as e:
            logger.exception(f"Pipeline failed: {e}")
            print(f"\n❌ Pipeline failed: {e}")
        finally:
            await self._cleanup()

        return self.state

    # ========== STEP 1: LOGIN ==========

    async def step_1_login(self) -> None:
        """
        Step 1: Authenticate with publication platform.

        Raises:
            RuntimeError: If login fails
        """
        self._print_step_header(1, "LOGIN")
        step_start = time.time()
        logger.info("Starting login")

        result = await self.navigator.execute("login")

        if not result.success:
            error_msg = f"Login failed: {result.error}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        step_duration = time.time() - step_start
        self.state.step_times['step_1'] = step_duration

        print("✅ Login successful")
        print(f"⏱️  Step 1 completed in {step_duration:.1f}s")
        logger.info(f"Login completed in {step_duration:.1f}s")

    # ========== STEPS 2-3: EXTRACT URLs ==========

    async def step_2_3_extract_urls(self) -> list[Article]:
        """
        Steps 2-3: Navigate publications and extract article URLs.

        Returns:
            List of Article objects with basic metadata
        """
        self._print_step_header("2-3", "EXTRACT URLs")
        step_start = time.time()
        logger.info(f"Extracting URLs from {len(settings.publication_paths)} publications")

        all_articles = []

        for pub_path in settings.publication_paths:
            articles = await self._process_publication(pub_path)
            all_articles.extend(articles)

        self.state.stats['extracted'] = len(all_articles)
        step_duration = time.time() - step_start
        self.state.step_times['step_2_3'] = step_duration

        print(f"\n✅ Total extracted: {len(all_articles)} articles")
        print(f"⏱️  Steps 2-3 completed in {step_duration:.1f}s")
        logger.info(f"Extracted {len(all_articles)} articles in {step_duration:.1f}s")

        # Save raw articles
        self._save_intermediate("raw_articles.json", all_articles)

        return all_articles

    async def _process_publication(self, pub_path: str) -> list[Article]:
        """
        Process single publication: get parent URL and extract articles.

        Args:
            pub_path: Publication path

        Returns:
            List of articles from this publication
        """
        print(f"\n📚 {pub_path}")
        logger.debug(f"Processing publication: {pub_path}")

        # Get parent URL
        result = await self.navigator.execute("extract_parent_url", publication_path=pub_path)
        if not result.success:
            logger.warning(f"Failed to get parent URL for {pub_path}: {result.error}")
            print(f"  ❌ Failed: {result.error}")
            return []

        parent_url = result.data.get("parent_url")
        print(f"  Parent: {parent_url[:70]}...")

        # Extract article URLs
        result = await self.navigator.execute("extract_urls", parent_url=parent_url)
        if not result.success:
            logger.warning(f"Failed to extract URLs from {pub_path}: {result.error}")
            print(f"  ❌ Failed: {result.error}")
            return []

        articles = result.data or []
        print(f"  ✅ {len(articles)} articles")
        logger.debug(f"Extracted {len(articles)} articles from {pub_path}")

        return articles

    # ========== STEP 4: CATEGORIZE ==========

    async def step_4_categorize(self, articles: list[Article]) -> list[Article]:
        """
        Step 4: Categorize articles and filter investment-related ones.

        Args:
            articles: Raw articles to categorize

        Returns:
            List of investment-related articles
        """
        self._print_step_header(4, "CATEGORIZE")
        step_start = time.time()
        logger.info(f"Categorizing {len(articles)} articles")

        model = self.model_selector.select_model("categorize")
        print(f"Model: {model}\n")
        logger.debug(f"Using model: {model}")

        investment_articles = []

        for i, article in enumerate(articles, 1):
            print(f"[{i}/{len(articles)}] {article.url[:60]}...")

            try:
                # Categorize
                result = await self.reasoner.categorize(article, model=model)
                category, subcategory = split_category(result.category)

                # Update article
                article.category = category
                article.subcategory = subcategory
                article.confidence = result.confidence

                # Filter investment articles
                if is_investment_category(category):
                    investment_articles.append(article)
                    print(f"  ✅ {category} > {subcategory}")
                    logger.debug(f"Investment article: {category}")
                else:
                    print(f"  ❌ {category}")
                    logger.debug(f"Non-investment: {category}")

            except Exception as e:
                logger.error(f"Categorization failed for {article.url}: {e}")
                print(f"  💥 Error: {e}")

        self.state.stats['investment'] = len(investment_articles)
        step_duration = time.time() - step_start
        self.state.step_times['step_4'] = step_duration

        print(f"\n✅ Investment articles: {len(investment_articles)}/{len(articles)}")
        print(f"⏱️  Step 4 completed in {step_duration:.1f}s")
        logger.info(f"Categorization complete: {len(investment_articles)} investment articles in {step_duration:.1f}s")

        # Save categorized
        self._save_intermediate("categorized_articles.json", investment_articles)

        return investment_articles

    # ========== STEP 5: DEDUPLICATE ==========

    async def step_5_deduplicate(self, articles: list[Article]) -> list[Article]:
        """
        Step 5: Remove duplicate articles using ChromaDB similarity search.

        Args:
            articles: Articles to deduplicate

        Returns:
            List of unique articles
        """
        self._print_step_header(5, "DEDUPLICATE")
        step_start = time.time()
        logger.info(f"Deduplicating {len(articles)} articles")

        print(f"Similarity threshold: {settings.chromadb_similarity_threshold}")
        print(f"Existing in DB: {self.chroma.collection.count()}\n")
        logger.debug(f"ChromaDB threshold: {settings.chromadb_similarity_threshold}")

        unique_articles = []
        duplicate_count = 0

        for i, article in enumerate(articles, 1):
            print(f"[{i}/{len(articles)}] {article.url[:60]}...")

            try:
                is_duplicate, existing_metadata = self.chroma.is_duplicate(article.description)

                if is_duplicate:
                    duplicate_count += 1
                    similar_url = existing_metadata.get('url', '')[:40]
                    print(f"  ⚠️  DUPLICATE (similar to: {similar_url}...)")
                    logger.debug(f"Duplicate found: {article.url}")
                else:
                    self.chroma.store_article(article)
                    unique_articles.append(article)
                    print(f"  ✅ UNIQUE")
                    logger.debug(f"Stored unique article: {article.url}")

            except Exception as e:
                logger.error(f"Deduplication error for {article.url}: {e}")
                print(f"  💥 Error: {e}")

        self.state.stats['unique'] = len(unique_articles)
        step_duration = time.time() - step_start
        self.state.step_times['step_5'] = step_duration

        print(f"\n✅ Unique: {len(unique_articles)} | Duplicates: {duplicate_count}")
        print(f"📦 ChromaDB total: {self.chroma.collection.count()}")
        print(f"⏱️  Step 5 completed in {step_duration:.1f}s")
        logger.info(f"Deduplication complete: {len(unique_articles)} unique articles in {step_duration:.1f}s")

        # Save unique
        self._save_intermediate("unique_articles.json", unique_articles)

        return unique_articles

    # ========== STEP 6: EXTRACT CONTENT ==========

    async def step_6_extract_content(self, articles: list[Article]) -> list[Article]:
        """
        Step 6: Extract full article content from URLs.

        Args:
            articles: Articles with URLs to extract

        Returns:
            List of articles with full content
        """
        self._print_step_header(6, "EXTRACT CONTENT")
        step_start = time.time()
        logger.info(f"Extracting content from {len(articles)} articles")

        # Set cookies from navigator
        cookies = await self.navigator.page.context.cookies()
        self.extractor.set_cookies(cookies)
        print("✅ Authenticated session ready\n")
        logger.debug("Cookies set for content extraction")

        successful_articles = []

        for i, article in enumerate(articles, 1):
            print(f"[{i}/{len(articles)}] {article.url[:60]}...")

            try:
                result = await self.extractor.execute(article.url)

                if result.success:
                    enriched = result.data

                    # Merge extracted data
                    article.title = article.title or enriched.title
                    article.content = enriched.content
                    article.author = article.author or enriched.author
                    article.publisher = article.publisher or enriched.publisher

                    successful_articles.append(article)
                    print(f"  ✅ {len(article.content)} chars")
                    logger.debug(f"Extracted content: {article.url}")
                else:
                    print(f"  ❌ {result.error}")
                    self.state.failed_urls.append(article.url)
                    logger.warning(f"Content extraction failed: {article.url} - {result.error}")

            except Exception as e:
                logger.error(f"Content extraction error for {article.url}: {e}")
                print(f"  💥 Error: {e}")
                self.state.failed_urls.append(article.url)

        self.state.stats['content'] = len(successful_articles)
        step_duration = time.time() - step_start
        self.state.step_times['step_6'] = step_duration

        print(f"\n✅ Content extracted: {len(successful_articles)}/{len(articles)}")
        print(f"⏱️  Step 6 completed in {step_duration:.1f}s")
        logger.info(f"Content extraction complete: {len(successful_articles)} articles in {step_duration:.1f}s")

        # Save with content
        self._save_intermediate("articles_with_content.json", successful_articles)

        return successful_articles

    # ========== STEP 7: SUMMARIZE ==========

    async def step_7_summarize(self, articles: list[Article]) -> list[Article]:
        """
        Step 7: Generate investment summaries using LLM (sequential execution).

        Args:
            articles: Articles with content to summarize

        Returns:
            List of articles with summaries
        """
        self._print_step_header(7, "SUMMARIZE")
        step_start = time.time()
        logger.info(f"Summarizing {len(articles)} articles")

        model = self.model_selector.select_model("summarize")

        print(f"Model: {model}\n")
        logger.debug(f"Using model: {model}")

        summarized_articles = []

        for i, article in enumerate(articles, 1):
            # Skip articles without content
            if not article.content or len(article.content) < 100:
                logger.debug(f"Skipping article without content: {article.url}")
                print(f"[{i}/{len(articles)}] ⚠️  No content: {article.title[:50]}...")
                continue

            print(f"[{i}/{len(articles)}] {article.title[:50]}...")

            try:
                result = await self.reasoner.execute("summarize", article, model=model)

                if result.success:
                    article.summary = result.data["summary"]
                    word_count = result.data['word_count']
                    summarized_articles.append(article)
                    print(f"  ✅ {word_count} words")
                    logger.debug(f"Summarized: {article.url} ({word_count} words)")
                else:
                    print(f"  ❌ {result.error}")
                    logger.warning(f"Summarization failed: {article.url} - {result.error}")

            except Exception as e:
                logger.error(f"Summarization error for {article.url}: {e}")
                print(f"  💥 Error: {e}")

        self.state.stats['summarized'] = len(summarized_articles)
        step_duration = time.time() - step_start
        self.state.step_times['step_7'] = step_duration

        avg_time = step_duration / len(articles) if articles else 0

        print(f"\n✅ Summarized: {len(summarized_articles)}/{len(articles)}")
        print(f"⏱️  Step 7 completed in {step_duration:.1f}s ({avg_time:.1f}s per article)")
        logger.info(f"Summarization complete: {len(summarized_articles)} articles in {step_duration:.1f}s")

        return summarized_articles

    # ========== STEP 8: SAVE RESULTS ==========

    async def step_8_save_results(self, articles: list[Article]) -> None:
        """
        Step 8: Save final newsletter articles to JSON.

        Args:
            articles: Final articles with summaries
        """
        self._print_step_header(8, "SAVE RESULTS")
        step_start = time.time()
        logger.info(f"Saving {len(articles)} final articles")

        Path("data").mkdir(exist_ok=True)

        output_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "pipeline_version": "1.0",
                "steps_completed": 8,
                "statistics": {
                    "extracted": self.state.stats['extracted'],
                    "investment": self.state.stats['investment'],
                    "unique": self.state.stats['unique'],
                    "content": self.state.stats['content'],
                    "summarized": self.state.stats['summarized'],
                    "failed": len(self.state.failed_urls)
                },
                "step_durations": self.state.step_times
            },
            "articles": [article.model_dump() for article in articles]
        }

        # Generate filename with current date
        date_str = datetime.now().strftime("%Y-%m-%d")
        output_file = f"data/newsletter_{date_str}.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        step_duration = time.time() - step_start
        self.state.step_times['step_8'] = step_duration

        print(f"💾 Saved: {output_file}")
        print(f"📊 Articles: {len(articles)}")
        print(f"⏱️  Step 8 completed in {step_duration:.1f}s")
        logger.info(f"Results saved to {output_file} in {step_duration:.1f}s")

    # ========== STEP 9: STORE IN RDB ==========

    async def step_9_store_rdb(self, articles: list[Article]) -> None:
        """
        Step 9: Store articles and summaries in relational database.

        Args:
            articles: Final articles with summaries
        """
        self._print_step_header(9, "STORE IN RDB")
        step_start = time.time()
        logger.info(f"Storing {len(articles)} articles in database")

        stored_count = 0

        for i, article in enumerate(articles, 1):
            print(f"[{i}/{len(articles)}] {article.title[:50]}...")

            try:
                article_id = self.rdb.store_article(article)
                stored_count += 1
                print(f"  ✅ Stored (ID: {article_id})")
                logger.debug(f"Stored article ID {article_id}: {article.url}")

            except Exception as e:
                logger.error(f"RDB store failed for {article.url}: {e}")
                print(f"  💥 Error: {e}")

        self.state.stats['stored_rdb'] = stored_count

        # Show statistics
        stats = self.rdb.get_statistics()
        step_duration = time.time() - step_start
        self.state.step_times['step_9'] = step_duration

        print(f"\n✅ Stored in database: {stored_count}/{len(articles)}")
        print(f"📊 Database statistics:")
        print(f"   Total articles: {stats['total_articles']}")
        print(f"   Total summaries: {stats['total_summaries']}")
        print(f"   Recent (7 days): {stats['recent_7_days']}")
        print(f"⏱️  Step 9 completed in {step_duration:.1f}s")
        logger.info(f"RDB storage complete: {stored_count} articles stored in {step_duration:.1f}s")

    # ========== HELPER METHODS ==========

    def _save_intermediate(self, filename: str, articles: list[Article]) -> None:
        """
        Save intermediate results.

        Args:
            filename: Output filename
            articles: Articles to save
        """
        Path("data").mkdir(exist_ok=True)
        filepath = f"data/{filename}"

        data = {
            "count": len(articles),
            "articles": [article.model_dump() for article in articles]
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.debug(f"Saved intermediate: {filepath}")

    async def _cleanup(self) -> None:
        """Cleanup pipeline resources."""
        logger.info("Cleaning up pipeline resources")
        print("\n🧹 Cleaning up...")

        try:
            if self._navigator:
                await self.navigator.execute("cleanup")
            if self._extractor and self._extractor.client:
                await self._extractor.client.aclose()
            if self._rdb:
                self.rdb.close()
            print("✅ Cleanup complete")
            logger.info("Cleanup successful")
        except Exception as e:
            logger.warning(f"Cleanup warning: {e}")
            print(f"⚠️  Cleanup warning: {e}")

    def _print_header(self) -> None:
        """Print pipeline header."""
        print("\n" + "=" * 80)
        print("🚀 NEWSLETTER PIPELINE - STEPS 1-9")
        print("=" * 80)

    def _print_step_header(self, step: int | str, name: str) -> None:
        """Print step header."""
        print("\n" + "=" * 80)
        print(f"STEP {step}: {name}")
        print("=" * 80)

    def _print_summary(self) -> None:
        """Print final pipeline summary."""
        print("\n" + "=" * 80)
        print("🎉 PIPELINE COMPLETE!")
        print("=" * 80)
        print(f"\n⏱️  TIMING BREAKDOWN:")
        print(f"   Step 1 (Login):          {self.state.step_times.get('step_1', 0):.1f}s")
        print(f"   Steps 2-3 (Extract):     {self.state.step_times.get('step_2_3', 0):.1f}s")
        print(f"   Step 4 (Categorize):     {self.state.step_times.get('step_4', 0):.1f}s")
        print(f"   Step 5 (Deduplicate):    {self.state.step_times.get('step_5', 0):.1f}s")
        print(f"   Step 6 (Content):        {self.state.step_times.get('step_6', 0):.1f}s")
        print(f"   Step 7 (Summarize):      {self.state.step_times.get('step_7', 0):.1f}s")
        print(f"   Step 8 (Save JSON):      {self.state.step_times.get('step_8', 0):.1f}s")
        print(f"   Step 9 (Store RDB):      {self.state.step_times.get('step_9', 0):.1f}s")
        print(f"   " + "-" * 50)
        print(f"   TOTAL:                   {self.state.duration:.1f}s")

        print(f"\n📊 STATISTICS:")
        print(f"   📥 Extracted:     {self.state.stats['extracted']}")
        print(f"   💼 Investment:    {self.state.stats['investment']}")
        print(f"   🔍 Unique:        {self.state.stats['unique']}")
        print(f"   📄 Content:       {self.state.stats['content']}")
        print(f"   📝 Summarized:    {self.state.stats['summarized']}")
        print(f"   🗄️  Stored (RDB):  {self.state.stats['stored_rdb']}")

        if self.state.failed_urls:
            print(f"   ⚠️  Failed:        {len(self.state.failed_urls)}")

        print("=" * 80)

        # Get database stats
        if self._rdb:
            db_stats = self.rdb.get_statistics()
            print(f"\n💾 DATABASE STATUS:")
            print(f"   Total articles: {db_stats['total_articles']}")
            print(f"   Total summaries: {db_stats['total_summaries']}")
            print(f"   Categories: {len(db_stats['by_category'])}")
            for cat, count in list(db_stats['by_category'].items())[:5]:
                print(f"      - {cat}: {count}")
            print("=" * 80)

        date_str = datetime.now().strftime("%Y-%m-%d")
        print(f"\n💾 OUTPUT FILES:")
        print(f"   📄 JSON: data/newsletter_{date_str}.json")
        print(f"   🗄️  SQLite: data/newsletter.db")


async def main():
    """Main entry point for pipeline execution."""
    pipeline = NewsletterPipeline()
    await pipeline.run()

    print("\n📱 Press Enter to exit...")
    input()


if __name__ == "__main__":
    asyncio.run(main())
