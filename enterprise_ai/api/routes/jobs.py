# api/routes/jobs.py
import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Request
from pydantic import BaseModel
from typing import Optional
from jobs.store import create_job, get_job
from api.middleware import verify_api_key
from api.response import APIResponse

logger = logging.getLogger("enterprise_ai.api.jobs")
router = APIRouter(prefix="/api/v1", tags=["jobs"])


class JobSearchRequest(BaseModel):
    query: str
    search_type: str = "company"  # company | government | general
    user_id: Optional[str] = None


@router.post("/jobs/search", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def search_jobs(
    request: Request,
    body: JobSearchRequest,
    background_tasks: BackgroundTasks
):
    logger.info(
        "Job search: %s type: %s",
        body.query, body.search_type
    )

    job_id = create_job(
        topic=body.query,
        user_id=body.user_id
    )

    background_tasks.add_task(
        _run_job_search,
        job_id,
        body.query,
        body.search_type
    )

    return APIResponse.success_response(
        data={
            "job_id": job_id,
            "status": "PENDING",
            "message": f"Searching jobs for: {body.query}"
        },
        request_id=getattr(request.state, "request_id", None)
    )


async def _run_job_search(job_id: str, query: str, search_type: str):
    import asyncio
    from datetime import datetime
    from jobs.store import update_job
    from agents.job_search.agent import run_job_search

    try:
        update_job(job_id, {"status": "RUNNING"})
        result = await asyncio.to_thread(run_job_search, query, search_type)
        update_job(job_id, {
            "status": "COMPLETED",
            "completed_at": datetime.utcnow().isoformat(),
            "result": {"job_listings": result}
        })
        logger.info("Job search completed: %s", job_id)
    except Exception as e:
        update_job(job_id, {
            "status": "FAILED",
            "error": str(e)
        })
        logger.error("Job search failed: %s", e)


@router.get("/jobs/status/{job_id}", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def get_job_search_status(request: Request, job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return APIResponse.success_response(
        data=job,
        request_id=getattr(request.state, "request_id", None)
    )