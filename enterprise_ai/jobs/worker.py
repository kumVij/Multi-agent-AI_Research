# jobs/worker.py
import httpx
import asyncio
import logging
import time
from datetime import datetime
from jobs.store import update_job, get_job
from orchestrator.graph import run_workflow
from services.database.model import save_report
from monitoring.metrics import research_requests_total, pipeline_duration_seconds, active_jobs

from core.context import set_request_id, set_session_id, set_user_id, clear_context

logger = logging.getLogger("enterprise_ai.jobs.worker")

async def process_research_job(
    job_id: str,
    topic: str,
    user_id: str = None,
    language: str = "English",
    webhook_url: str = None,
    request_id: str = None
):
    if request_id:
        set_request_id(request_id)
    set_session_id(job_id)
    if user_id:
        set_user_id(user_id)

    start_time = time.time()
    active_jobs.inc()
    try:
        update_job(job_id, {"status": "RUNNING"})
        logger.info("Job started: %s topic: %s", job_id, topic)

        result = await asyncio.to_thread(run_workflow, topic, user_id, language)

        duration = time.time() - start_time
        pipeline_duration_seconds.observe(duration)
        research_requests_total.labels(status="success", language=language).inc()

        session_id = result.get("session_id") or job_id
        final_report = result.get("final_report", "")

        # Update job store
        job_data = {
            "status": "COMPLETED",
            "completed_at": datetime.utcnow().isoformat(),
            "result": {
                "session_id": session_id,
                "final_report": final_report,
                "execution_log": result.get("execution_log", []),
                "start_time": result.get("start_time"),
                "end_time": result.get("end_time"),
                "status": result.get("status"),
                "evaluation_scores": result.get("evaluation_scores", {})
            }
        }
        update_job(job_id, job_data)
        logger.info("Job completed: %s in %.2f seconds", job_id, duration)

        # Wire database persistence: save report to sqlite
        try:
            save_report(
                session_id=session_id,
                topic=topic,
                report=final_report,
                user_id=user_id,
                execution_time=f"{duration:.2f}"
            )
            logger.info("Saved report to database for session %s", session_id)
        except Exception as db_err:
            logger.exception("Failed to save report to database: %s", db_err)

        # Wire webhook notifications: call notify_webhook if webhook_url is set
        if webhook_url:
            current_job = get_job(job_id)
            asyncio.create_task(notify_webhook(webhook_url, current_job))

    except Exception as e:
        duration = time.time() - start_time
        research_requests_total.labels(status="failed", language=language).inc()
        logger.exception("Job failed: %s", job_id)
        
        job_data = {
            "status": "FAILED",
            "error": str(e),
            "completed_at": datetime.utcnow().isoformat()
        }
        update_job(job_id, job_data)

        # Wire webhook notifications on failure
        if webhook_url:
            current_job = get_job(job_id)
            asyncio.create_task(notify_webhook(webhook_url, current_job))

    finally:
        active_jobs.dec()
        clear_context()

async def notify_webhook(webhook_url: str, job_data: dict):
    try:
        logger.info("Sending webhook notification to %s", webhook_url)
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=job_data, timeout=10)
            logger.info("Webhook notified. Status: %d", response.status_code)
    except Exception as e:
        logger.warning("Webhook notification failed: %s", e)