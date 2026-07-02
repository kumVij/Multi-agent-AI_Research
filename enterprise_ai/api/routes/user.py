# api/routes/user.py
import logging
from fastapi import APIRouter, HTTPException, Depends, Request
from api.middleware import verify_api_key
from api.response import APIResponse
from services.database.model import get_reports_by_user

logger = logging.getLogger("enterprise_ai.api.user")
router = APIRouter(prefix="/api/v1", tags=["users"])

@router.get("/users/{user_id}/history", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def get_user_history(request: Request, user_id: str, limit: int = 20):
    try:
        reports = get_reports_by_user(user_id=user_id, limit=limit)
        serialized_reports = []
        for r in reports:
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
                "user_id": user_id,
                "reports": serialized_reports,
                "total_reports": len(serialized_reports)
            },
            request_id=getattr(request.state, "request_id", None)
        )
    except Exception as e:
        logger.exception("Failed to get user history for user: %s", user_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/users/{user_id}/stats", response_model=APIResponse, dependencies=[Depends(verify_api_key)])
async def get_user_stats(request: Request, user_id: str):
    try:
        reports = get_reports_by_user(user_id=user_id, limit=1000)
        total = len(reports)
        
        avg_exec_time = 0.0
        exec_times = [float(r.execution_time_seconds) for r in reports if r.execution_time_seconds and r.execution_time_seconds.replace('.', '', 1).isdigit()]
        if exec_times:
            avg_exec_time = sum(exec_times) / len(exec_times)
            
        topics = [r.topic for r in reports if r.topic]
        unique_topics_count = len(set(topics))
        
        return APIResponse.success_response(
            data={
                "user_id": user_id,
                "total_reports_generated": total,
                "unique_topics_count": unique_topics_count,
                "average_execution_time_seconds": round(avg_exec_time, 2)
            },
            request_id=getattr(request.state, "request_id", None)
        )
    except Exception as e:
        logger.exception("Failed to get user stats for user: %s", user_id)
        raise HTTPException(status_code=500, detail=str(e))
