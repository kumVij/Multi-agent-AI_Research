# core/context.py
import contextvars
from typing import Optional, Dict, Any

_request_id_ctx = contextvars.ContextVar("request_id", default=None)
_user_id_ctx = contextvars.ContextVar("user_id", default=None)
_session_id_ctx = contextvars.ContextVar("session_id", default=None)

def set_request_id(request_id: Optional[str]) -> Any:
    return _request_id_ctx.set(request_id)

def get_request_id() -> Optional[str]:
    return _request_id_ctx.get()

def set_user_id(user_id: Optional[str]) -> Any:
    return _user_id_ctx.set(user_id)

def get_user_id() -> Optional[str]:
    return _user_id_ctx.get()

def set_session_id(session_id: Optional[str]) -> Any:
    return _session_id_ctx.set(session_id)

def get_session_id() -> Optional[str]:
    return _session_id_ctx.get()

def get_log_context() -> Dict[str, Any]:
    """Helper to return current context variables as dict for logging."""
    context = {}
    
    req_id = get_request_id()
    if req_id:
        context["request_id"] = req_id
        
    usr_id = get_user_id()
    if usr_id:
        context["user_id"] = usr_id
        
    sess_id = get_session_id()
    if sess_id:
        context["session_id"] = sess_id
        
    return context

def clear_context() -> None:
    _request_id_ctx.set(None)
    _user_id_ctx.set(None)
    _session_id_ctx.set(None)
