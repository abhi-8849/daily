"""
Tests for AgentState model.

Path: tests/test_models/test_agent_state.py
"""

from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from daily.models.agent_state import AgentState, AgentStep


class TestAgentStateCreation:
    """Test AgentState initialization."""

    def test_default_initialization(self):
        """Test AgentState creates with default values."""
        state = AgentState()

        assert state.current_step == AgentStep.INIT
        assert state.completed_steps == []
        assert state.failed_steps == {}
        assert state.discovered_publication_id is None
        assert state.article_urls == []
        assert state.processed_articles == 0
        assert state.failed_article_urls == []
        assert isinstance(state.start_time, datetime)
        assert state.end_time is None
        assert state.errors == []

    def test_custom_initialization(self):
        """Test AgentState with custom values."""
        start = datetime.now()
        state = AgentState(
            current_step=AgentStep.LOGIN,
            discovered_publication_id="21219",
            article_urls=["url1", "url2"],
            processed_articles=5,
            start_time=start
        )

        assert state.current_step == AgentStep.LOGIN
        assert state.discovered_publication_id == "21219"
        assert len(state.article_urls) == 2
        assert state.processed_articles == 5
        assert state.start_time == start


class TestAgentStepTransitions:
    """Test step completion and failure handling."""

    def test_mark_complete_advances_step(self):
        """Test mark_complete advances to next step."""
        state = AgentState()

        state.mark_complete(AgentStep.INIT)
        assert AgentStep.INIT in state.completed_steps
        assert state.current_step == AgentStep.LOGIN

        state.mark_complete(AgentStep.LOGIN)
        assert AgentStep.LOGIN in state.completed_steps
        assert state.current_step == AgentStep.DISCOVER_PUBLICATION_ID

    def test_mark_complete_idempotent(self):
        """Test marking same step complete multiple times."""
        state = AgentState()

        state.mark_complete(AgentStep.INIT)
        state.mark_complete(AgentStep.INIT)  # Second call

        # Should only appear once
        assert state.completed_steps.count(AgentStep.INIT) == 1

    def test_mark_failed_sets_failed_state(self):
        """Test mark_failed changes state to FAILED."""
        state = AgentState()

        state.mark_failed(AgentStep.LOGIN, "Authentication failed")

        assert AgentStep.LOGIN in state.failed_steps
        assert state.failed_steps[AgentStep.LOGIN] == "Authentication failed"
        assert state.current_step == AgentStep.FAILED
        assert "login: Authentication failed" in state.errors

    def test_mark_failed_accumulates_errors(self):
        """Test multiple failures accumulate in errors list."""
        state = AgentState()

        state.mark_failed(AgentStep.LOGIN, "Auth failed")
        state.mark_failed(AgentStep.EXTRACT_ARTICLE_URLS, "No articles found")

        assert len(state.errors) == 2
        assert len(state.failed_steps) == 2


class TestArticleTracking:
    """Test article URL and failure tracking."""

    def test_add_failed_article(self):
        """Test tracking failed article extraction."""
        state = AgentState()

        state.add_failed_article("https://toi.com/article1", "Timeout")

        assert "https://toi.com/article1" in state.failed_article_urls
        assert any("article1" in err.lower() for err in state.errors)

    def test_add_failed_article_no_duplicates(self):
        """Test same URL not added twice to failed list."""
        state = AgentState()

        state.add_failed_article("https://toi.com/article1", "Error 1")
        state.add_failed_article("https://toi.com/article1", "Error 2")

        # URL only appears once in failed list
        assert state.failed_article_urls.count("https://toi.com/article1") == 1
        # But both errors are recorded
        assert len(state.errors) == 2

    def test_success_rate_calculation(self):
        """Test success_rate property calculation."""
        state = AgentState()

        # No articles yet
        assert state.success_rate == 0.0

        # Add article URLs
        state.article_urls = ["url1", "url2", "url3", "url4", "url5"]

        # Process 3 successfully
        state.processed_articles = 3

        # 3/5 = 0.6
        assert state.success_rate == 0.6

    def test_success_rate_all_failed(self):
        """Test success_rate when all articles fail."""
        state = AgentState()
        state.article_urls = ["url1", "url2"]
        state.processed_articles = 0

        assert state.success_rate == 0.0

    def test_success_rate_all_succeeded(self):
        """Test success_rate when all articles succeed."""
        state = AgentState()
        state.article_urls = ["url1", "url2"]
        state.processed_articles = 2

        assert state.success_rate == 1.0


class TestRecovery:
    """Test crash recovery logic."""

    def test_can_recover_after_login(self):
        """Test recovery possible after login completes."""
        state = AgentState()
        state.mark_complete(AgentStep.INIT)
        state.mark_complete(AgentStep.LOGIN)

        assert state.can_recover() is True

    def test_cannot_recover_before_login(self):
        """Test recovery not possible if login never completed."""
        state = AgentState()
        state.mark_complete(AgentStep.INIT)
        state.mark_failed(AgentStep.LOGIN, "Failed")

        assert state.can_recover() is False

    def test_can_recover_with_partial_progress(self):
        """Test recovery possible with some completed steps."""
        state = AgentState()
        state.mark_complete(AgentStep.INIT)
        state.mark_complete(AgentStep.LOGIN)
        state.mark_complete(AgentStep.DISCOVER_PUBLICATION_ID)
        state.mark_failed(AgentStep.EXTRACT_ARTICLE_URLS, "Error")

        assert state.can_recover() is True


class TestTimingAndProgress:
    """Test duration and progress calculations."""

    def test_duration_before_completion(self):
        """Test duration returns None before completion."""
        state = AgentState()
        assert state.duration is None

    def test_duration_after_completion(self):
        """Test duration calculation after completion."""
        state = AgentState()
        state.start_time = datetime.now() - timedelta(seconds=10)
        state.end_time = datetime.now()

        assert state.duration is not None
        assert state.duration > 0
        assert state.duration < 15  # Should be ~10 seconds

    def test_progress_percentage_initial(self):
        """Test progress at start is 0."""
        state = AgentState()
        assert state.progress_percentage == 0.0

    def test_progress_percentage_midway(self):
        """Test progress percentage calculation."""
        state = AgentState()

        # Complete first 3 steps
        state.mark_complete(AgentStep.INIT)
        state.mark_complete(AgentStep.LOGIN)
        state.mark_complete(AgentStep.DISCOVER_PUBLICATION_ID)

        # Progress should be > 0 and < 1
        assert 0.0 < state.progress_percentage < 1.0

    def test_progress_percentage_complete(self):
        """Test progress at completion."""
        state = AgentState()

        # Complete 10/11 meaningful steps
        workflow_steps = [
            s for s in AgentStep if s not in [AgentStep.INIT, AgentStep.FAILED]
        ]

        for step in workflow_steps[:-1]:  # Complete all but last
            state.mark_complete(step)

        # Should be close to 1.0
        assert 0.9 <= state.progress_percentage <= 1


class TestValidation:
    """Test field validation rules."""

    def test_discovered_publication_id_format(self):
        """Test publication ID must be digits only."""
        # Valid
        state = AgentState(discovered_publication_id="21219")
        assert state.discovered_publication_id == "21219"

        # Invalid - contains letters
        with pytest.raises(ValidationError) as exc_info:
            AgentState(discovered_publication_id="abc123")

        errors = exc_info.value.errors()
        assert any("String should match pattern" in str(e) for e in errors)

    def test_processed_articles_non_negative(self):
        """Test processed_articles cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            AgentState(processed_articles=-1)

        errors = exc_info.value.errors()
        assert any("greater than or equal to 0" in str(e).lower() for e in errors)

    def test_model_serialization(self):
        """Test state can be serialized to dict."""
        state = AgentState(
            current_step=AgentStep.LOGIN,
            discovered_publication_id="21219",
            article_urls=["url1", "url2"]
        )

        data = state.model_dump()

        assert data["current_step"] == AgentStep.LOGIN
        assert data["discovered_publication_id"] == "21219"
        assert data["article_urls"] == ["url1", "url2"]

    def test_model_json_serialization(self):
        """Test state can be serialized to JSON."""
        state = AgentState(
            current_step=AgentStep.LOGIN,
            discovered_publication_id="21219"
        )

        json_str = state.model_dump_json()

        assert "login" in json_str
        assert "21219" in json_str
