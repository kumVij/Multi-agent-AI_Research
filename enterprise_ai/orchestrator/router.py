# orchestrator/router.py
import logging
from langgraph.graph import END
from core.state import ResearchState
from core.enums import WorkflowStatus

logger = logging.getLogger("enterprise_ai.orchestrator.router")


def should_proceed(state: ResearchState) -> str:
    status = state.get("status", "")
    logger.info("Routing — status: %s", status)

    if status == WorkflowStatus.FAILED:
        return END
    if status == WorkflowStatus.DRAFTED:
        return "analysis"
    if status == WorkflowStatus.REVIEWING:
        return "review"
    if status == WorkflowStatus.REVIEWED:
        return "citation"
    if status == WorkflowStatus.CITED:
        return "translation"
    if status == WorkflowStatus.TRANSLATED:
        return "output"

    return END