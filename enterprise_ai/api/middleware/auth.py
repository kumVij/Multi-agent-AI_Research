# api/middleware/auth.py
import logging
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address
from config.settings import settings

logger = logging.getLogger("enterprise_ai.api.middleware.auth")

# ── Rate limiter ──────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)

# ── API key auth ──────────────────────────────────────────────────────────────
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    # if no key is configured, skip auth (development mode)
    if not settings.api_secret_key:
        return None
    if api_key != settings.api_secret_key:
        logger.warning("Invalid API key attempt")
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing API key"
        )
    return api_key
