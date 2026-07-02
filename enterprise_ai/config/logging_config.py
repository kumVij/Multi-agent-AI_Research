# config/logging_config.py — structured logging setup
import logging
import sys
import structlog
from config.settings import settings
from core.context import get_log_context

def add_context_vars(logger, method_name, event_dict):
    """Processor to inject contextvars values like request_id and session_id into event_dict."""
    context = get_log_context()
    for k, v in context.items():
        if v is not None:
            event_dict[k] = v
    return event_dict

def setup_logging():
    # Configure stdlib logging to route through structlog
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # Clear root handlers to avoid duplicate logs
    logging.root.handlers = []
    
    # Base configuration for standard library logging
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        stream=sys.stdout,
    )
    
    # Choose renderer based on whether stdout is a TTY
    is_tty = sys.stdout.isatty()
    
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_context_vars,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if is_tty:
        # Development mode: human-readable colored logs
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    else:
        # Production mode: structured JSON logs
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ]
        
    structlog.configure(
        processors=processors,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    logger = structlog.get_logger("enterprise_ai")
    logger.info("Logging initialised", log_level=settings.log_level, is_tty=is_tty)
    return logger
