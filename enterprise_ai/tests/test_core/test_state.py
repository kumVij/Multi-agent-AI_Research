# tests/test_core/test_state.py
import pytest
from core.state import ResearchState
from core.enums import WorkflowStatus

def test_research_state_creation():
    """Verify that ResearchState dictionary structure can be correctly instantiated and supports expected keys."""
    state = ResearchState(
        session_id="test-session",
        topic="AI Agents",
        user_id="user-1",
        local_context="local info",
        research_output="research raw",
        analysis_output="analysis results",
        draft_report="draft report",
        reviewed_report="reviewed report",
        final_report="final report",
        output_file="output.md",
        status=WorkflowStatus.COMPLETE,
        current_agent="evaluator",
        error=None,
        retry_count=0,
        execution_log=[],
        start_time="2026-06-02T12:00:00Z",
        end_time="2026-06-02T12:05:00Z",
        language="English",
        translated_report="",
        cited_report="",
        evaluation_scores={"relevance": 5.0}
    )
    
    assert state["session_id"] == "test-session"
    assert state["topic"] == "AI Agents"
    assert state["status"] == WorkflowStatus.COMPLETE
    assert state["evaluation_scores"]["relevance"] == 5.0

def test_workflow_status_enum():
    """Verify values of WorkflowStatus enum reflect actual lowercase definitions in core/enums.py."""
    assert WorkflowStatus.RESEARCHING == "researching"
    assert WorkflowStatus.DRAFTED == "drafted"
    assert WorkflowStatus.REVIEWING == "reviewing"
    assert WorkflowStatus.REVIEWED == "reviewed"
    assert WorkflowStatus.CITED == "cited"
    assert WorkflowStatus.TRANSLATED == "translated"
    assert WorkflowStatus.COMPLETE == "complete"
    assert WorkflowStatus.FAILED == "failed"
    assert WorkflowStatus.EVALUATED == "evaluated"
