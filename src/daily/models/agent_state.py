"""
ReAct agent state model for workflow tracking.

Path: src/daily/models/agent_state.py
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class AgentStep(str, Enum):
    """
    Agent workflow steps in order.

    Each step represents a major phase in the ReAct loop.
    """

    INIT = "init"
    LOGIN = "login"
    DISCOVER_PUBLICATION_ID = "discover_publication_id"
    EXTRACT_ARTICLE_URLS = "extract_article_urls"
    FETCH_ARTICLE_CONTENT = "fetch_article_content"
    DEDUPLICATE = "deduplicate"
    CATEGORIZE = "categorize"
    SUMMARIZE = "summarize"
    GENERATE_NEWSLETTER = "generate_newsletter"
    SEND_EMAIL = "send_email"
    COMPLETE = "complete"
    FAILED = "failed"


class AgentState(BaseModel):
    """
    ReAct agent execution state.

    Tracks current step, completed steps, errors, and metadata
    for crash recovery and observability.

    Attributes:
        current_step: Active workflow step
        completed_steps: Successfully completed steps
        failed_steps: Steps that failed with errors
        discovered_publication_id: Today's publication ID (for URL construction)
        article_urls: Extracted article URLs from edition page
        processed_articles: Count of successfully processed articles
        failed_article_urls: URLs that failed content extraction
        start_time: Execution start timestamp
        end_time: Execution end timestamp (if complete)
        errors: Error messages by step

    Examples:
        >>> state = AgentState()
        >>> state.current_step
        <AgentStep.INIT: 'init'>
        >>> state.mark_complete(AgentStep.LOGIN)
        >>> AgentStep.LOGIN in state.completed_steps
        True
        >>> state.discovered_publication_id = "21219"
        >>> state.discovered_publication_id
        '21219'
    """

    model_config = ConfigDict(
        validate_assignment=True,
        use_enum_values=False
    )

    current_step: AgentStep = Field(
        default=AgentStep.INIT,
        description="Current workflow step"
    )
    completed_steps: list[AgentStep] = Field(
        default_factory=list,
        description="Successfully completed steps"
    )
    failed_steps: dict[AgentStep, str] = Field(
        default_factory=dict,
        description="Failed steps with error messages"
    )

    # Dynamic data discovered at runtime
    discovered_publication_id: str | None = Field(
        default=None,
        pattern=r"^\d+$",
        description="Today's publication ID (discovered in DISCOVER_PUBLICATION_ID step)"
    )

    # Data tracking
    article_urls: list[str] = Field(
        default_factory=list,
        description="Extracted article URLs"
    )
    processed_articles: int = Field(
        default=0,
        ge=0,
        description="Number of processed articles"
    )
    failed_article_urls: list[str] = Field(
        default_factory=list,
        description="Article URLs that failed content extraction"
    )

    # Timing
    start_time: datetime = Field(
        default_factory=datetime.now,
        description="Execution start time"
    )
    end_time: datetime | None = Field(
        default=None,
        description="Execution end time"
    )

    # Error tracking
    errors: list[str] = Field(
        default_factory=list,
        description="All error messages"
    )


    def mark_complete(self, step: AgentStep) -> None:
        """
        Mark step as successfully completed.

        Args:
            step: Completed workflow step

        Examples:
            >>> state.mark_complete(AgentStep.LOGIN)
            >>> state.current_step == AgentStep.DISCOVER_PUBLICATION_ID
            True
        """
        if step not in self.completed_steps:
            self.completed_steps.append(step)

        # Auto-advance to next step
        steps_order = list(AgentStep)
        current_idx = steps_order.index(step)
        if current_idx + 1 < len(steps_order):
            self.current_step = steps_order[current_idx + 1]


    def mark_failed(self, step: AgentStep, error: str) -> None:
        """
        Mark step as failed with error message.

        Args:
            step: Failed workflow step
            error: Error description

        Examples:
            >>> state.mark_failed(AgentStep.LOGIN, "Auth failed")
            >>> state.current_step
            <AgentStep.FAILED: 'failed'>
        """
        self.failed_steps[step] = error
        self.errors.append(f"{step.value}: {error}")
        self.current_step = AgentStep.FAILED


    def add_failed_article(self, url: str, error: str) -> None:
        """
        Track failed article extraction.

        Args:
            url: Article URL that failed
            error: Error message

        Examples:
            >>> state.add_failed_article(
            ...     "https://toi.com/stories/.../article-1",
            ...     "Content extraction timeout"
            ... )
            >>> len(state.failed_article_urls)
            1
        """
        if url not in self.failed_article_urls:
            self.failed_article_urls.append(url)
        self.errors.append(f"Article {url}: {error}")


    def can_recover(self) -> bool:
        """
        Check if agent can recover from current state.

        Recovery possible if:
        - At least LOGIN completed
        - Not stuck in FAILED state with no progress

        Returns:
            True if recovery possible

        Examples:
            >>> state.mark_complete(AgentStep.LOGIN)
            >>> state.can_recover()
            True
        """
        if self.current_step == AgentStep.FAILED:
            return len(self.completed_steps) > 1

        return AgentStep.LOGIN in self.completed_steps


    @property
    def duration(self) -> float | None:
        """
        Get execution duration in seconds.

        Returns:
            Duration in seconds, or None if not complete

        Examples:
            >>> state.end_time = datetime.now()
            >>> state.duration > 0
            True
        """
        if not self.end_time:
            return None
        return (self.end_time - self.start_time).total_seconds()


    @property
    def progress_percentage(self) -> float:
        """
        Calculate progress as percentage.

        Returns:
            Progress from 0.0 to 1.0

        Examples:
            >>> state.completed_steps = [AgentStep.INIT, AgentStep.LOGIN]
            >>> state.progress_percentage > 0.1
            True
        """
        total_steps = len(
            [s for s in AgentStep if s not in [AgentStep.INIT, AgentStep.FAILED]]
        )

        if total_steps == 0:
            return 0.0
        return len(self.completed_steps) / total_steps


    @property
    def success_rate(self) -> float:
        """
        Calculate article extraction success rate.

        Returns:
            Success rate from 0.0 to 1.0

        Examples:
            >>> state.article_urls = ["url1", "url2", "url3"]
            >>> state.processed_articles = 2
            >>> state.failed_article_urls = ["url3"]
            >>> state.success_rate
            0.666...
        """
        total_articles = len(self.article_urls)
        if total_articles == 0:
            return 0.0

        successful = self.processed_articles
        return successful / total_articles
