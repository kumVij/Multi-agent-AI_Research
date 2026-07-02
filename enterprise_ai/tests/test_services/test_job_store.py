# tests/test_services/test_job_store.py
"""
Unit tests for the in-memory (non-Redis) job store.
Tests run against the dict-based fallback that is always active in CI
(no real Redis required).
"""
import pytest
import threading
from unittest.mock import patch

# Force the store module to use in-memory backend by making Redis unavailable
import jobs.store as store_module

@pytest.fixture(autouse=True)
def reset_store():
    """
    Before each test, reset the in-memory store to an empty dict and
    guarantee we are using the dict-based backend (no Redis).
    """
    original_use_redis = store_module._use_redis
    store_module._use_redis = False
    store_module._store = {}
    store_module._lock = threading.Lock()
    yield
    # Restore
    store_module._use_redis = original_use_redis


class TestCreateJob:
    def test_create_job_returns_job_id(self):
        """create_job must return a non-empty string job ID."""
        from jobs.store import create_job
        job_id = create_job(topic="AI agents")
        assert isinstance(job_id, str)
        assert len(job_id) > 0

    def test_create_job_stores_pending_status(self):
        """Newly created job must have PENDING status."""
        from jobs.store import create_job, get_job
        job_id = create_job(topic="Machine Learning")
        job = get_job(job_id)
        assert job["status"] == "PENDING"

    def test_create_job_stores_topic(self):
        """Job record must persist the topic string correctly."""
        from jobs.store import create_job, get_job
        job_id = create_job(topic="Quantum Cryptography")
        job = get_job(job_id)
        assert job["topic"] == "Quantum Cryptography"

    def test_create_job_stores_user_id(self):
        """Job record must persist optional user_id."""
        from jobs.store import create_job, get_job
        job_id = create_job(topic="LLMs", user_id="user-99")
        job = get_job(job_id)
        assert job["user_id"] == "user-99"

    def test_create_job_unique_ids(self):
        """Each call to create_job must return a unique ID."""
        from jobs.store import create_job
        ids = {create_job(topic=f"topic-{i}") for i in range(20)}
        assert len(ids) == 20


class TestGetJob:
    def test_get_job_existing(self):
        """get_job returns the correct job dict for a known ID."""
        from jobs.store import create_job, get_job
        job_id = create_job(topic="NLP")
        job = get_job(job_id)
        assert job is not None
        assert job["job_id"] == job_id

    def test_get_job_nonexistent_returns_none(self):
        """get_job returns None for an unknown job ID."""
        from jobs.store import get_job
        result = get_job("does-not-exist-99999")
        assert result is None


class TestUpdateJob:
    def test_update_job_status(self):
        """update_job correctly mutates job status."""
        from jobs.store import create_job, get_job, update_job
        job_id = create_job(topic="Fusion Energy")
        update_job(job_id, {"status": "RUNNING"})
        job = get_job(job_id)
        assert job["status"] == "RUNNING"

    def test_update_job_result(self):
        """update_job can store an arbitrary result dict."""
        from jobs.store import create_job, get_job, update_job
        job_id = create_job(topic="Climate Change")
        update_job(job_id, {
            "status": "COMPLETED",
            "result": {"final_report": "Report content here"}
        })
        job = get_job(job_id)
        assert job["status"] == "COMPLETED"
        assert job["result"]["final_report"] == "Report content here"

    def test_update_job_nonexistent_noop(self):
        """update_job on a non-existent ID should not raise an error."""
        from jobs.store import update_job
        # Should not raise
        update_job("ghost-id", {"status": "FAILED"})


class TestDeleteJob:
    def test_delete_job_removes_entry(self):
        """delete_job removes the job and subsequent get returns None."""
        from jobs.store import create_job, get_job, delete_job
        job_id = create_job(topic="Space Exploration")
        assert get_job(job_id) is not None

        deleted = delete_job(job_id)
        assert deleted is True
        assert get_job(job_id) is None

    def test_delete_job_nonexistent_returns_false(self):
        """delete_job returns False when the job does not exist."""
        from jobs.store import delete_job
        result = delete_job("phantom-id")
        assert result is False


class TestListJobs:
    def test_list_jobs_empty(self):
        """list_jobs returns empty list when no jobs exist."""
        from jobs.store import list_jobs
        jobs = list_jobs()
        assert jobs == []

    def test_list_jobs_returns_all_when_no_pagination(self):
        """list_jobs returns all jobs with a large page size."""
        from jobs.store import create_job, list_jobs
        for i in range(5):
            create_job(topic=f"Topic {i}")
        jobs = list_jobs(page=1, size=100)
        assert len(jobs) == 5

    def test_list_jobs_pagination_page1(self):
        """First page with size=3 returns first 3 jobs (newest first)."""
        from jobs.store import create_job, list_jobs
        for i in range(7):
            create_job(topic=f"Topic {i}")
        page1 = list_jobs(page=1, size=3)
        assert len(page1) == 3

    def test_list_jobs_pagination_page2(self):
        """Second page returns the next batch of results."""
        from jobs.store import create_job, list_jobs
        for i in range(7):
            create_job(topic=f"Topic {i}")
        page2 = list_jobs(page=2, size=3)
        # Page 2 of 7 items with size 3 = 3 items
        assert len(page2) == 3

    def test_list_jobs_status_filter(self):
        """list_jobs with status filter only returns matching jobs."""
        from jobs.store import create_job, update_job, list_jobs
        job1 = create_job(topic="Running job")
        update_job(job1, {"status": "RUNNING"})
        create_job(topic="Pending job 1")
        create_job(topic="Pending job 2")

        running = list_jobs(status="RUNNING", size=100)
        assert len(running) == 1
        assert running[0]["job_id"] == job1

        pending = list_jobs(status="PENDING", size=100)
        assert len(pending) == 2

    def test_list_jobs_sorted_newest_first(self):
        """Jobs must be sorted by created_at in descending order."""
        from jobs.store import create_job, list_jobs
        import time
        ids = []
        for i in range(3):
            ids.append(create_job(topic=f"Sorted {i}"))
            time.sleep(0.01)  # Ensure distinct timestamps

        jobs = list_jobs(page=1, size=100)
        # Most recently created should be first
        assert jobs[0]["job_id"] == ids[-1]
        assert jobs[-1]["job_id"] == ids[0]


class TestCountJobs:
    def test_count_jobs_empty(self):
        from jobs.store import count_jobs
        assert count_jobs() == 0

    def test_count_jobs_total(self):
        from jobs.store import create_job, count_jobs
        create_job(topic="A")
        create_job(topic="B")
        create_job(topic="C")
        assert count_jobs() == 3

    def test_count_jobs_by_status(self):
        from jobs.store import create_job, update_job, count_jobs
        j1 = create_job(topic="X")
        j2 = create_job(topic="Y")
        update_job(j1, {"status": "COMPLETED"})

        assert count_jobs(status="COMPLETED") == 1
        assert count_jobs(status="PENDING") == 1
