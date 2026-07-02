# core/state.py
from typing import TypedDict, Optional, List, Dict, Any
from core.enums import WorkflowStatus


class ResearchState(TypedDict):
    # ── Input ────────────────────────────────────────────────────────────────
    session_id: str
    topic: str
    user_id: Optional[str]

    # ── Pipeline outputs ─────────────────────────────────────────────────────
    local_context: str
    research_output: str
    analysis_output: str
    draft_report: str
    reviewed_report: str
    final_report: str
    output_file: str

    # ── Control ──────────────────────────────────────────────────────────────
    status: str
    current_agent: str
    error: Optional[str]
    retry_count: int

    # ── Observability ────────────────────────────────────────────────────────
    execution_log: List[Dict[str, Any]]
    start_time: Optional[str]
    end_time: Optional[str]

    # ── Translation & Citation & Evaluation ──────────────────────────────────
    language: str
    translated_report: str
    cited_report: str
    evaluation_scores: Dict[str, Any]