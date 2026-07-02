# api/routes/research.py
import logging
import time
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Request
from fastapi.responses import StreamingResponse
import asyncio
import json
from api.schemas import ResearchRequest
from jobs.store import create_job, get_job
from jobs.worker import process_research_job
from api.middleware import verify_api_key, limiter
from services.scheduler.scheduler import schedule_daily, schedule_weekly
from services.scheduler.scheduler import scheduler as apscheduler
from api.response import APIResponse
from config.settings import settings
from sqlalchemy import text

logger = logging.getLogger("enterprise_ai.api.research")
router = APIRouter(prefix="/api/v1", tags=["research"])

START_TIME = time.time()


@router.post("/research", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit("5/minute")
async def run_research_endpoint(
    request: Request,
    body: ResearchRequest,
    background_tasks: BackgroundTasks
):
    logger.info("Research request: %s", body.topic)
    job_id = create_job(topic=body.topic, user_id=body.user_id)
    background_tasks.add_task(
        process_research_job,
        job_id,
        body.topic,
        body.user_id,
        body.language,
        body.webhook_url,
        getattr(request.state, "request_id", None)
    )
    return APIResponse.success_response(
        data={
            "job_id": job_id,
            "status": "PENDING",
            "message": f"Research started for topic: {body.topic}"
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/status/{job_id}", response_model=APIResponse)
async def get_research_status(request: Request, job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return APIResponse.success_response(
        data=job,
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/jobs", response_model=APIResponse)
async def list_all_jobs(request: Request, page: int = 1, size: int = 20):
    from jobs.store import list_jobs
    all_jobs = list_jobs()
    # Sort jobs descending by creation time so newest show first
    all_jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    total = len(all_jobs)
    start = (page - 1) * size
    end = start + size
    paginated_jobs = all_jobs[start:end]
    
    return APIResponse.success_response(
        data={
            "jobs": paginated_jobs,
            "total": total,
            "page": page,
            "size": size
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.delete("/research/jobs/{job_id}", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def cancel_and_delete_job(request: Request, job_id: str):
    from jobs.store import delete_job, get_job
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    deleted = delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=500, detail="Failed to delete job")
        
    return APIResponse.success_response(
        data={"message": f"Job '{job_id}' successfully cancelled and deleted"},
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/history", response_model=APIResponse)
async def get_history(request: Request, page: int = 1, size: int = 20):
    from services.database.model import get_reports
    reports = get_reports(limit=1000)  # Fetch reports to handle pagination locally
    total = len(reports)
    
    start = (page - 1) * size
    end = start + size
    paginated_reports = reports[start:end]
    
    serialized_reports = []
    for r in paginated_reports:
        serialized_reports.append({
            "id": r.id,
            "session_id": r.session_id,
            "topic": r.topic,
            "user_id": r.user_id,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "execution_time_seconds": r.execution_time_seconds,
            "final_report_preview": r.final_report[:200] if r.final_report else ""
        })
        
    return APIResponse.success_response(
        data={
            "reports": serialized_reports,
            "total": total,
            "page": page,
            "size": size
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/reports/{session_id}", response_model=APIResponse)
async def get_report_by_session_id(request: Request, session_id: str):
    from services.database.model import get_report_by_session
    report = get_report_by_session(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    return APIResponse.success_response(
        data={
            "id": report.id,
            "session_id": report.session_id,
            "topic": report.topic,
            "user_id": report.user_id,
            "status": report.status,
            "created_at": report.created_at.isoformat() if report.created_at else None,
            "execution_time_seconds": report.execution_time_seconds,
            "final_report": report.final_report
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/health", response_model=APIResponse)
async def health(request: Request):
    checks = {
        "redis": "disconnected",
        "chromadb": "unavailable",
        "groq_api": "unreachable",
        "database": "disconnected"
    }
    
    # 1. Check Redis connection
    import redis
    try:
        r = redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=1)
        r.ping()
        checks["redis"] = "connected"
    except Exception:
        pass
        
    # 2. Check Database connection
    from services.database.model import get_db
    try:
        with get_db() as db:
            db.execute(text("SELECT 1"))
            checks["database"] = "connected"
    except Exception:
        pass

    # 3. Check Chromadb availability
    import os
    if os.path.exists(settings.chroma_persist_dir):
        checks["chromadb"] = "available"
    else:
        try:
            import chromadb
            checks["chromadb"] = "available"
        except ImportError:
            pass

    # 4. Check Groq API reachability via quick socket connection
    import socket
    from urllib.parse import urlparse
    try:
        url = urlparse(settings.groq_base_url)
        host = url.hostname or "api.groq.com"
        port = url.port or (443 if url.scheme == "https" else 80)
        socket.setdefaulttimeout(1)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        checks["groq_api"] = "reachable"
    except Exception:
        pass

    uptime = time.time() - START_TIME
    status = "healthy" if checks["database"] == "connected" else "unhealthy"
    
    return APIResponse.success_response(
        data={
            "status": status,
            "version": settings.app_version,
            "checks": checks,
            "uptime_seconds": round(uptime, 2)
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/stream/{job_id}")
async def stream_research_status(job_id: str):
    async def event_generator():
        max_polls = 120
        poll = 0
        while poll < max_polls:
            job = get_job(job_id)
            if not job:
                yield f"data: {json.dumps({'error': 'job not found'})}\n\n"
                break

            yield f"data: {json.dumps({'status': job['status'], 'result': job.get('result')})}\n\n"

            if job["status"] in ("COMPLETED", "FAILED"):
                break

            await asyncio.sleep(2)
            poll += 1

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"}
    )


@router.get("/research/compare", response_model=APIResponse)
async def compare_reports(
    request: Request,
    topic: str,
    session_id_1: str,
    session_id_2: str
):
    from services.database.model import get_report_by_session
    r1 = get_report_by_session(session_id_1)
    r2 = get_report_by_session(session_id_2)

    if not r1 or not r2:
        raise HTTPException(
            status_code=404,
            detail="One or both reports not found for the given session IDs"
        )

    # use LLM to compare
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=settings.default_model)
    comparison = llm.invoke(f"""
    Compare these two research reports on '{topic}'.
    Identify: what changed, what improved, what was lost.

    Report 1:
    {r1.final_report[:1000]}

    Report 2:
    {r2.final_report[:1000]}
    """)

    return APIResponse.success_response(
        data={
            "topic": topic,
            "comparison": comparison.content
        },
        request_id=getattr(request.state, "request_id", None)
    )


VALID_DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}


@router.post("/research/schedule/daily", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def create_daily_schedule(request: Request, topic: str, hour: int = 8, user_id: str = None):
    if not 0 <= hour <= 23:
        raise HTTPException(status_code=422, detail="hour must be between 0 and 23")
    try:
        schedule_daily(topic=topic, hour=hour, user_id=user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    return APIResponse.success_response(
        data={
            "message": f"Daily research scheduled for '{topic}' at {hour:02d}:00",
            "topic": topic,
            "schedule": "daily",
            "hour": hour,
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.post("/research/schedule/weekly", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def create_weekly_schedule(
    request: Request,
    topic: str,
    day: str = "monday",
    hour: int = 8,
    user_id: str = None
):
    if day.lower() not in VALID_DAYS:
        raise HTTPException(status_code=422, detail=f"day must be one of: {', '.join(sorted(VALID_DAYS))}")
    if not 0 <= hour <= 23:
        raise HTTPException(status_code=422, detail="hour must be between 0 and 23")
    try:
        schedule_weekly(topic=topic, day=day.lower(), hour=hour, user_id=user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    return APIResponse.success_response(
        data={
            "message": f"Weekly research scheduled for '{topic}' on {day.capitalize()} at {hour:02d}:00",
            "topic": topic,
            "schedule": "weekly",
            "day": day.lower(),
            "hour": hour,
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.get("/research/schedules", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def list_schedules(request: Request):
    jobs = apscheduler.get_jobs()
    return APIResponse.success_response(
        data={
            "schedules": [
                {
                    "id": job.id,
                    "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger),
                }
                for job in jobs
            ]
        },
        request_id=getattr(request.state, "request_id", None)
    )


@router.delete("/research/schedule/{schedule_id}", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def cancel_schedule(request: Request, schedule_id: str):
    job = apscheduler.get_job(schedule_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")
    apscheduler.remove_job(schedule_id)
    return APIResponse.success_response(
        data={"message": f"Schedule '{schedule_id}' cancelled"},
        request_id=getattr(request.state, "request_id", None)
    )