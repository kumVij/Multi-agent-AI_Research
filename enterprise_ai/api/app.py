# api/app.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from api.routes.research import router
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from api.middleware import limiter, RequestIDMiddleware, setup_cors
from config.logging_config import setup_logging
from prometheus_fastapi_instrumentator import Instrumentator
from services.scheduler.scheduler import start_scheduler, stop_scheduler
from api.routes.jobs import router as jobs_router
from api.routes.user import router as user_router
from api.exceptions import (
    EnterpriseAIError,
    enterprise_ai_exception_handler,
    validation_exception_handler,
    http_exception_handler,
    global_exception_handler,
)
from config.settings import settings

setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Validate required configs like Groq API keys on startup
    settings.validate_required()
    
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Enterprise AI Research System",
    version=settings.app_version,
    description="Multi-agent AI research pipeline",
    lifespan=lifespan
)

# Instrument Prometheus metrics
Instrumentator().instrument(app).expose(app)

# Apply middlewares (Request ID first so standard logging can access it)
app.add_middleware(RequestIDMiddleware)
setup_cors(app)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(EnterpriseAIError, enterprise_ai_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

app.include_router(router)
app.include_router(jobs_router)
app.include_router(user_router)
