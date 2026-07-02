# agents/base.py — base agent class
import logging
import time
from abc import ABC, abstractmethod
from core.exceptions import AgentExecutionError, RateLimitError


class BaseAgent(ABC):
    """Abstract base class for all agents in the pipeline."""

    def __init__(self, name: str, max_retries: int = 3, retry_delay: int = 60):
        self.name = name
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.logger = logging.getLogger(f"enterprise_ai.agents.{name}")

    @abstractmethod
    def execute(self, *args, **kwargs) -> str:
        """Execute the agent's core task. Must be implemented by subclasses."""
        ...

    def run_with_retry(self, *args, **kwargs) -> str:
        """Execute with automatic retry on rate-limit errors."""
        for attempt in range(self.max_retries):
            try:
                if attempt > 0:
                    time.sleep(10)  # small courtesy delay between attempts
                return self.execute(*args, **kwargs)
            except Exception as exc:
                err = str(exc).lower()
                if "rate_limit" in err or "ratelimit" in err:
                    wait = (attempt + 1) * self.retry_delay
                    self.logger.warning(
                        "[%s] Rate-limited — waiting %ds before retry %d/%d",
                        self.name, wait, attempt + 1, self.max_retries,
                    )
                    time.sleep(wait)
                else:
                    self.logger.error("[%s] Non-retryable error: %s", self.name, exc)
                    raise AgentExecutionError(
                        f"Agent '{self.name}' failed: {exc}"
                    ) from exc

        raise RateLimitError(
            f"Agent '{self.name}' failed after {self.max_retries} retries due to rate limiting"
        )
