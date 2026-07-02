# services/scheduler/scheduler.py
import logging
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from orchestrator.graph import run_workflow
from jobs.store import create_job, update_job
from datetime import datetime

logger = logging.getLogger("enterprise_ai.scheduler")

scheduler = AsyncIOScheduler()


async def scheduled_research(topic: str, user_id: str = None):
    logger.info("Scheduled research triggered for: %s", topic)
    job_id = create_job(topic=topic, user_id=user_id)
    try:
        from jobs.worker import process_research_job
        await process_research_job(job_id=job_id, topic=topic, user_id=user_id)
        logger.info("Scheduled research pipeline finished for: %s (job_id: %s)", topic, job_id)
    except Exception as e:
        logger.error("Scheduled research helper execution failed: %s", e)


def schedule_daily(topic: str, hour: int = 8, user_id: str = None):
    scheduler.add_job(
        scheduled_research,
        CronTrigger(hour=hour, minute=0),
        args=[topic, user_id],
        id=f"daily_{topic.replace(' ', '_')}",
        replace_existing=True
    )
    logger.info("Scheduled daily research for '%s' at %d:00", topic, hour)


def schedule_weekly(topic: str, day: str = "monday",
                    hour: int = 8, user_id: str = None):
    scheduler.add_job(
        scheduled_research,
        CronTrigger(day_of_week=day, hour=hour),
        args=[topic, user_id],
        id=f"weekly_{topic.replace(' ', '_')}",
        replace_existing=True
    )
    logger.info("Scheduled weekly research for '%s' on %s", topic, day)


def start_scheduler():
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler():
    scheduler.shutdown()