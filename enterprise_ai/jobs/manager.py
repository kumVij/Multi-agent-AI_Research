# jobs/manager.py
import logging
from jobs.store import create_job, get_job, list_jobs
from jobs.worker import process_research_job

logger = logging.getLogger("enterprise_ai.jobs.manager")

class JobManager:
    """Central coordinator for background research jobs."""

    async def submit(self, topic: str, user_id: str = None) -> str:
        """Create a job and return its ID. Worker runs separately."""
        job_id = create_job(topic=topic, user_id=user_id)
        logger.info("Job created: %s topic: %s", job_id, topic)
        return job_id

    def get_status(self, job_id: str) -> dict:
        job = get_job(job_id)
        if not job:
            return None
        return job

    def get_all_jobs(self) -> list:
        return list_jobs()

    def is_complete(self, job_id: str) -> bool:
        job = get_job(job_id)
        if not job:
            return False
        return job["status"] in ("COMPLETED", "FAILED")

# global singleton
job_manager = JobManager()