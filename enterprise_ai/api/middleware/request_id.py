# api/middleware/request_id.py
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
from core.context import set_request_id, clear_context

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Extract existing Request-ID if provided, otherwise generate a new one
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())
        
        # Save request ID to request state and context vars
        request.state.request_id = request_id
        set_request_id(request_id)
        
        try:
            # Call the next handler
            response: Response = await call_next(request)
        finally:
            clear_context()
        
        # Add request ID to response header
        response.headers["X-Request-ID"] = request_id
        return response
