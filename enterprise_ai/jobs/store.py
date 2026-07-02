import redis
import json
import threading
from uuid import uuid4
from datetime import datetime
from config.settings import settings

try:
    _redis = redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=2,
        socket_connect_timeout=2,
    )
    _redis.ping()
    _use_redis = True
except Exception:
    _use_redis = False
    _store = {}
    _lock = threading.Lock()

JOB_TTL = 86400  # 24 hours

def create_job(topic: str, user_id: str = None) -> str:
    job_id = str(uuid4())
    job = {
        "job_id": job_id,
        "topic": topic,
        "user_id": user_id,
        "status": "PENDING",
        "result": None,
        "error": None,
        "created_at": datetime.utcnow().isoformat(),
        "completed_at": None
    }
    if _use_redis:
        _redis.setex(f"job:{job_id}", JOB_TTL, json.dumps(job))
    else:
        with _lock:
            _store[job_id] = job
    return job_id

def update_job(job_id: str, data: dict):
    if _use_redis:
        raw = _redis.get(f"job:{job_id}")
        if raw:
            job = json.loads(raw)
            job.update(data)
            _redis.setex(f"job:{job_id}", JOB_TTL, json.dumps(job))
    else:
        with _lock:
            if job_id in _store:
                _store[job_id].update(data)

def get_job(job_id: str) -> dict:
    if _use_redis:
        raw = _redis.get(f"job:{job_id}")
        return json.loads(raw) if raw else None
    return _store.get(job_id)

def delete_job(job_id: str) -> bool:
    if _use_redis:
        return _redis.delete(f"job:{job_id}") > 0
    else:
        with _lock:
            if job_id in _store:
                del _store[job_id]
                return True
            return False

def count_jobs(status: str = None) -> int:
    if _use_redis:
        keys = _redis.keys("job:*")
        if not status:
            return len(keys)
        count = 0
        for k in keys:
            raw = _redis.get(k)
            if raw:
                job = json.loads(raw)
                if job.get("status") == status:
                    count += 1
        return count
    else:
        with _lock:
            if not status:
                return len(_store)
            return sum(1 for job in _store.values() if job.get("status") == status)

def list_jobs(page: int = 1, size: int = 20, status: str = None) -> list:
    if _use_redis:
        keys = _redis.keys("job:*")
        jobs = []
        for k in keys:
            raw = _redis.get(k)
            if raw:
                job = json.loads(raw)
                if not status or job.get("status") == status:
                    jobs.append(job)
    else:
        with _lock:
            if not status:
                jobs = list(_store.values())
            else:
                jobs = [job for job in _store.values() if job.get("status") == status]

    # Sort descending by created_at
    jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)

    # Apply pagination
    start = (page - 1) * size
    end = start + size
    return jobs[start:end]