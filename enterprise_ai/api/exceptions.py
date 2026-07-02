# api/exceptions.py
import logging
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.response import APIResponse

logger = logging.getLogger("enterprise_ai.api.exceptions")

class EnterpriseAIError(Exception):
    """Base exception for all domain-specific errors in Enterprise AI."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

async def enterprise_ai_exception_handler(request: Request, exc: EnterpriseAIError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    logger.error("Domain exception: %s (code=%s)", exc.message, exc.code, extra={"details": exc.details})
    
    response = APIResponse.error_response(
        code=exc.code,
        message=exc.message,
        details=exc.details,
        request_id=request_id
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response.model_dump()
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    # Convert error structure into a clean summary
    details = exc.errors()
    logger.warning("Validation error on request: %s", details)
    
    response = APIResponse.error_response(
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
        request_id=request_id
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=response.model_dump()
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    logger.warning("HTTP exception occurred: %s (status=%d)", exc.detail, exc.status_code)
    
    response = APIResponse.error_response(
        code=f"HTTP_{exc.status_code}",
        message=str(exc.detail),
        request_id=request_id
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump()
    )

async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    logger.exception("Unhandled exception occurred: %s", str(exc))
    
    response = APIResponse.error_response(
        code="INTERNAL_ERROR",
        message="An unexpected internal error occurred.",
        request_id=request_id
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response.model_dump()
    )
