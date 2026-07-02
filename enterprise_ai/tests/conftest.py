# tests/conftest.py
import os
import pytest
from unittest.mock import MagicMock, patch

# Force SQLite in-memory and disable external calls
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["GROQ_API_KEY"] = "mock_groq_key"
os.environ["API_SECRET_KEY"] = "test_secret_key"
os.environ["REDIS_URL"] = "redis://localhost:6379/1"

from config.settings import settings
settings.database_url = "sqlite:///:memory:"
settings.groq_api_key = "mock_groq_key"
settings.api_secret_key = "test_secret_key"

from core.state import ResearchState
from core.enums import WorkflowStatus
from services.database.model import Base, engine

@pytest.fixture(autouse=True)
def setup_db():
    """Create all SQLite tables before each test and drop them after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def test_client():
    """FastAPI TestClient with mock rate limits and authentication."""
    from fastapi.testclient import TestClient
    from api.app import app
    
    with TestClient(app) as client:
        yield client

@pytest.fixture
def sample_state():
    """Pre-populated ResearchState fixture."""
    return ResearchState(
        session_id="test-session-123",
        topic="quantum computing",
        user_id="user-456",
        local_context="Some local documents about quantum computing.",
        research_output="Draft research info.",
        analysis_output="Analysis details.",
        draft_report="Draft report text.",
        reviewed_report="Reviewed report text.",
        final_report="Final polished report.",
        output_file="quantum_computing.md",
        status=WorkflowStatus.RESEARCHING,
        current_agent="research",
        error=None,
        retry_count=0,
        execution_log=[],
        start_time="2026-06-02T12:00:00Z",
        end_time=None,
        language="English",
        translated_report="",
        cited_report="",
        evaluation_scores={}
    )

@pytest.fixture(autouse=True)
def mock_llm_calls():
    """Automatically mock all external CrewAI and LangChain LLM calls during tests."""
    with patch("crewai.Crew.kickoff") as mock_kickoff, \
         patch("langchain_groq.ChatGroq.invoke") as mock_groq_invoke, \
         patch("services.memory.semantic_memory.semantic_memory.recall") as mock_recall, \
         patch("services.memory.semantic_memory.semantic_memory.remember") as mock_remember:
        
        # Mock CrewAI kickoff response
        mock_kickoff_result = MagicMock()
        mock_kickoff_result.__str__.return_value = "Mocked CrewAI Research Output"
        mock_kickoff.return_value = mock_kickoff_result
        
        # Mock LangChain ChatGroq invoke response
        mock_groq_result = MagicMock()
        mock_groq_result.content = "Mocked ChatGroq response content"
        mock_groq_invoke.return_value = mock_groq_result
        
        # Mock ChromaDB semantic memory
        mock_recall.return_value = []
        mock_remember.return_value = None
        
        yield {
            "kickoff": mock_kickoff,
            "groq_invoke": mock_groq_invoke,
            "recall": mock_recall,
            "remember": mock_remember
        }
