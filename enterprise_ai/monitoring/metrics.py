# monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge
from contextlib import contextmanager
import time

research_requests_total = Counter(
    "research_requests_total",
    "Total research requests",
    ["status", "language"]
)

pipeline_duration_seconds = Histogram(
    "pipeline_duration_seconds",
    "Time to complete full pipeline",
    buckets=[30, 60, 120, 180, 300, 600]
)

active_jobs = Gauge(
    "active_jobs",
    "Currently running research jobs"
)

agent_failures_total = Counter(
    "agent_failures_total",
    "Agent execution failures",
    ["agent_name"]
)

# New metrics for Phase 4
agent_duration_seconds = Histogram(
    "agent_duration_seconds",
    "Time spent running each agent node",
    ["agent_name"],
    buckets=[1.0, 5.0, 15.0, 30.0, 60.0, 120.0, 300.0]
)

rag_retrieval_duration_seconds = Histogram(
    "rag_retrieval_duration_seconds",
    "Time spent retrieving documents from Chroma DB",
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
)

job_queue_size = Gauge(
    "job_queue_size",
    "Number of pending jobs in queue"
)

@contextmanager
def track_agent_duration(agent_name: str):
    """Context manager to track agent execution time and failure rates."""
    start = time.time()
    try:
        yield
    except Exception as e:
        agent_failures_total.labels(agent_name=agent_name).inc()
        raise e
    finally:
        duration = time.time() - start
        agent_duration_seconds.labels(agent_name=agent_name).observe(duration)

@contextmanager
def track_request(language: str = "English"):
    """Context manager to track whole research request execution time and status."""
    start = time.time()
    active_jobs.inc()
    try:
        yield
        research_requests_total.labels(status="success", language=language).inc()
    except Exception as e:
        research_requests_total.labels(status="failed", language=language).inc()
        raise e
    finally:
        active_jobs.dec()
        duration = time.time() - start
        pipeline_duration_seconds.observe(duration)

# Alias for compatibility with implementation plan
track_agent_execution = track_agent_duration