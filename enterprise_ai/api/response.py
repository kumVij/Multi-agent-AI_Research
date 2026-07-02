# api/response.py
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field

class ErrorDetail(BaseModel):
    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Any] = Field(None, description="Optional error context details")

class APIResponse(BaseModel):
    success: bool = Field(..., description="Indicates if the request was successful")
    data: Optional[Any] = Field(None, description="The payload of the response")
    error: Optional[ErrorDetail] = Field(None, description="Details of the error if unsuccessful")
    request_id: Optional[str] = Field(None, description="Unique identifier for the request trace")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of the response"
    )

    @classmethod
    def success_response(cls, data: Any = None, request_id: Optional[str] = None) -> "APIResponse":
        return cls(
            success=True,
            data=data,
            request_id=request_id
        )

    @classmethod
    def error_response(cls, code: str, message: str, details: Optional[Any] = None, request_id: Optional[str] = None) -> "APIResponse":
        return cls(
            success=False,
            error=ErrorDetail(code=code, message=message, details=details),
            request_id=request_id
        )
