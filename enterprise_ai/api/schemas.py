# api/schemas.py
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from config.settings import settings
import enum


class WorkflowStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ResearchRequest(BaseModel):
    topic: str = Field(..., description="Topic of the research")
    language: str = Field("English", description="Target language of the report")
    user_id: Optional[str] = Field(None, description="Optional ID of the requesting user")
    webhook_url: Optional[str] = Field(None, description="Optional webhook URL to notify when completed")

    @field_validator("topic")
    @classmethod
    def validate_topic_length(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Topic must be at least 2 characters long")
        if len(v) > settings.max_topic_length:
            raise ValueError(f"Topic cannot exceed {settings.max_topic_length} characters")
        return v

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        v = v.strip()
        if not v.isalpha():
            raise ValueError("Language must be a clean alphabetical string")
        return v
        
    model_config = {
        "json_schema_extra": {
            "example": {
                "topic": "Quantum Computing Innovations in 2026",
                "language": "English",
                "user_id": "usr_998877",
                "webhook_url": "https://api.myenterprise.com/webhooks/research"
            }
        }
    }


class ResearchResponse(BaseModel):
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    topic: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class JobListResponse(BaseModel):
    jobs: List[JobStatusResponse]
    total: int
    page: int
    size: int


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number")
    size: int = Field(20, ge=1, le=100, description="Items per page")


class UserHistory(BaseModel):
    user_id: str
    reports: List[dict]
    total_reports: int


class HealthResponse(BaseModel):
    status: str
    version: str
    checks: Dict[str, str] = Field(default_factory=dict)
    uptime_seconds: Optional[float] = None