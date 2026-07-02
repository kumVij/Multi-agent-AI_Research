# tests/test_agents/test_base_agent.py
"""
Unit tests for agents/base.py — BaseAgent retry logic.
All external calls (actual agent execution) are mocked.
"""
import pytest
import time
from unittest.mock import MagicMock, patch, call
from agents.base import BaseAgent
from core.exceptions import AgentExecutionError, RateLimitError


# ── Concrete stub agent for testing ─────────────────────────────────────────

class StubAgent(BaseAgent):
    """Minimal concrete implementation of BaseAgent for test purposes."""

    def __init__(self, max_retries=3, retry_delay=1):
        super().__init__(name="stub_agent", max_retries=max_retries, retry_delay=retry_delay)
        self._execute_fn = MagicMock(return_value="stub_result")

    def execute(self, *args, **kwargs) -> str:
        return self._execute_fn(*args, **kwargs)


# ── Success tests ─────────────────────────────────────────────────────────────

class TestBaseAgentSuccess:
    def test_run_with_retry_returns_on_success(self):
        """run_with_retry returns the execute() result on first call."""
        agent = StubAgent()
        result = agent.run_with_retry("quantum")
        assert result == "stub_result"
        agent._execute_fn.assert_called_once_with("quantum")

    def test_run_with_retry_calls_execute_with_args(self):
        """run_with_retry correctly passes positional and keyword arguments."""
        agent = StubAgent()
        agent.run_with_retry("topic", language="French")
        agent._execute_fn.assert_called_once_with("topic", language="French")


# ── Retry on rate limit tests ────────────────────────────────────────────────

class TestBaseAgentRateLimit:
    def test_retries_on_rate_limit_error(self):
        """Agent retries when a rate_limit error string appears in exception."""
        agent = StubAgent(max_retries=3, retry_delay=0)

        # Fail twice with rate_limit, succeed third time
        agent._execute_fn.side_effect = [
            Exception("rate_limit exceeded"),
            Exception("rate_limit exceeded"),
            "recovered_result",
        ]

        with patch("time.sleep"):  # Don't actually wait in tests
            result = agent.run_with_retry("topic")

        assert result == "recovered_result"
        assert agent._execute_fn.call_count == 3

    def test_ratelimit_keyword_also_triggers_retry(self):
        """'ratelimit' (no underscore) in error message also triggers retry."""
        agent = StubAgent(max_retries=2, retry_delay=0)
        agent._execute_fn.side_effect = [
            Exception("ratelimit hit"),
            "ok",
        ]
        with patch("time.sleep"):
            result = agent.run_with_retry("topic")
        assert result == "ok"

    def test_max_retries_exhaustion_raises_rate_limit_error(self):
        """After max_retries rate-limit failures, RateLimitError is raised."""
        agent = StubAgent(max_retries=3, retry_delay=0)
        agent._execute_fn.side_effect = Exception("rate_limit exceeded")

        with patch("time.sleep"):
            with pytest.raises(RateLimitError) as exc_info:
                agent.run_with_retry("topic")

        assert "stub_agent" in str(exc_info.value)
        assert agent._execute_fn.call_count == 3

    def test_retry_delay_increases_with_attempt(self):
        """Wait time should scale with retry attempt number."""
        agent = StubAgent(max_retries=3, retry_delay=10)
        agent._execute_fn.side_effect = Exception("rate_limit exceeded")

        sleep_calls = []
        original_sleep = time.sleep

        with patch("time.sleep", side_effect=lambda s: sleep_calls.append(s)):
            with pytest.raises(RateLimitError):
                agent.run_with_retry("topic")

        # Waits: attempt 0 → 10s, attempt 1 → 20s, attempt 2 → 30s
        assert sleep_calls == [10, 20, 30]


# ── Non-retryable error tests ────────────────────────────────────────────────

class TestBaseAgentNonRetryable:
    def test_non_retryable_error_raises_immediately(self):
        """An error without 'rate_limit' triggers AgentExecutionError immediately."""
        agent = StubAgent(max_retries=3, retry_delay=0)
        agent._execute_fn.side_effect = Exception("connection refused")

        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run_with_retry("topic")

        # Must only have been called ONCE — no retries for non-rate-limit errors
        agent._execute_fn.assert_called_once()
        assert "stub_agent" in str(exc_info.value)

    def test_non_retryable_wraps_original_cause(self):
        """AgentExecutionError must chain the original exception as __cause__."""
        agent = StubAgent()
        original = Exception("disk full")
        agent._execute_fn.side_effect = original

        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run_with_retry("topic")

        assert exc_info.value.__cause__ is original

    def test_agent_name_in_error_message(self):
        """Error message must include the agent name for easier debugging."""
        agent = StubAgent(max_retries=1, retry_delay=0)
        agent._execute_fn.side_effect = Exception("some fatal error")

        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run_with_retry("topic")

        assert "stub_agent" in str(exc_info.value)


# ── Configuration tests ──────────────────────────────────────────────────────

class TestBaseAgentConfiguration:
    def test_custom_max_retries(self):
        """Agent respects custom max_retries configuration."""
        agent = StubAgent(max_retries=5, retry_delay=0)
        agent._execute_fn.side_effect = Exception("rate_limit exceeded")

        with patch("time.sleep"):
            with pytest.raises(RateLimitError):
                agent.run_with_retry("topic")

        assert agent._execute_fn.call_count == 5

    def test_max_retries_one_is_single_attempt(self):
        """max_retries=1 means only one execution attempt, no actual retries."""
        agent = StubAgent(max_retries=1, retry_delay=0)
        agent._execute_fn.side_effect = Exception("rate_limit exceeded")

        with patch("time.sleep"):
            with pytest.raises(RateLimitError):
                agent.run_with_retry("topic")

        agent._execute_fn.assert_called_once()
