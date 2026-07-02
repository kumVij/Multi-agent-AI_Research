# orchestrator/graph.py
import uuid
import time
import structlog
from datetime import datetime
# pyrefly: ignore [missing-import]
from langgraph.graph import StateGraph, END
from agents.citation.agent import run_citation
from agents.translation.agent import run_translation

from core.state import ResearchState
from core.enums import WorkflowStatus
from orchestrator.router import should_proceed
from orchestrator.checkpointer import get_checkpointer
from agents.research.agent import run_research
from agents.analysis.agent import run_analysis
from agents.critic.agent import run_review
from agents.writer.agent import run_polish
from agents.evaluator.agent import run_evaluation
from services.memory.semantic_memory import semantic_memory
from core.context import set_session_id, set_user_id, clear_context
from monitoring.metrics import track_agent_duration

logger = structlog.get_logger("enterprise_ai.orchestrator.graph")


def _log_entry(state: ResearchState, agent: str) -> list:
    return state.get("execution_log", []) + [{
        "agent": agent,
        "status": "complete",
        "timestamp": datetime.utcnow().isoformat()
    }]


def research_node(state: ResearchState) -> dict:
    logger.info("Research node starting", topic=state["topic"])
    start_time = time.time()
    try:
        with track_agent_duration("research"):
            draft = run_research(state["topic"])
        duration = time.time() - start_time
        logger.info("Research node complete", duration_seconds=round(duration, 3))
        return {
            "draft_report": draft,
            "status": WorkflowStatus.DRAFTED,
            "current_agent": "analysis",
            "execution_log": _log_entry(state, "research")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error("Research node failed", error=str(e), duration_seconds=round(duration, 3))
        return {"status": WorkflowStatus.FAILED, "error": str(e)}


def analysis_node(state: ResearchState) -> dict:
    logger.info("Analysis node starting")
    start_time = time.time()
    try:
        with track_agent_duration("analysis"):
            analysis = run_analysis(state["draft_report"])
        duration = time.time() - start_time
        logger.info("Analysis node complete", duration_seconds=round(duration, 3))
        return {
            "analysis_output": analysis,
            "status": WorkflowStatus.REVIEWING,
            "current_agent": "critic",
            "execution_log": _log_entry(state, "analysis")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.warning("Analysis node failed — continuing", error=str(e), duration_seconds=round(duration, 3))
        return {
            "analysis_output": "",
            "status": WorkflowStatus.REVIEWING,
            "current_agent": "critic"
        }


def review_node(state: ResearchState) -> dict:
    logger.info("Review node starting")
    start_time = time.time()
    try:
        combined = state["draft_report"]
        if state.get("analysis_output"):
            combined += f"\n\n## Analysis Insights\n\n{state['analysis_output']}"
        with track_agent_duration("critic"):
            reviewed = run_review(combined)
        duration = time.time() - start_time
        logger.info("Review node complete", duration_seconds=round(duration, 3))
        return {
            "reviewed_report": reviewed,
            "status": WorkflowStatus.REVIEWED,
            "current_agent": "writer",
            "execution_log": _log_entry(state, "critic")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error("Review node failed", error=str(e), duration_seconds=round(duration, 3))
        return {"status": WorkflowStatus.FAILED, "error": str(e)}


def output_node(state: ResearchState) -> dict:
    logger.info("Output node starting")
    start_time = time.time()
    try:
        with track_agent_duration("writer"):
            final = run_polish(state["reviewed_report"], state["topic"])
        
        # after completing, store for future use
        semantic_memory.remember(state["session_id"], state["topic"], final)

        duration = time.time() - start_time
        logger.info("Output node complete", duration_seconds=round(duration, 3))
        return {
            "final_report": final,
            "status": WorkflowStatus.COMPLETE,
            "current_agent": "evaluator",
            "execution_log": _log_entry(state, "writer")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error("Output node failed", error=str(e), duration_seconds=round(duration, 3))
        return {"status": WorkflowStatus.FAILED, "error": str(e)}


def run_workflow(topic: str, user_id: str = None, language: str = "English") -> dict:
    """Main entry point — run the full pipeline."""
    session_id = str(uuid.uuid4())
    
    # Bind context variables for this workflow execution run
    set_session_id(session_id)
    if user_id:
        set_user_id(user_id)
        
    logger.info("Starting workflow", session_id=session_id, topic=topic, user_id=user_id, language=language)
    
    graph = build_graph()

    initial_state = ResearchState(
        session_id=session_id,
        topic=topic,
        user_id=user_id,
        local_context="",
        research_output="",
        analysis_output="",
        draft_report="",
        reviewed_report="",
        final_report="",
        output_file="",
        status=WorkflowStatus.RESEARCHING,
        current_agent="research",
        error=None,
        retry_count=0,
        execution_log=[],
        start_time=datetime.utcnow().isoformat(),
        end_time=None,
        language=language,
        translated_report="",
        cited_report="",
        evaluation_scores={}
    )

    try:
        config = {"configurable": {"thread_id": session_id}}
        result = graph.invoke(initial_state, config=config)
        logger.info("Workflow completed successfully", session_id=session_id)
        return result
    except Exception as e:
        logger.error("Workflow failed", error=str(e), session_id=session_id)
        raise e
    finally:
        clear_context()


def citation_node(state: ResearchState) -> dict:
    logger.info("Citation node starting")
    start_time = time.time()
    try:
        with track_agent_duration("citation"):
            cited = run_citation(state["reviewed_report"])
        duration = time.time() - start_time
        logger.info("Citation node complete", duration_seconds=round(duration, 3))
        return {
            "reviewed_report": cited,
            "status": WorkflowStatus.CITED,
            "current_agent": "translation",
            "execution_log": _log_entry(state, "citation")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.warning("Citation node failed — continuing", error=str(e), duration_seconds=round(duration, 3))
        return {
            "status": WorkflowStatus.CITED,
            "current_agent": "translation"
        }


def translation_node(state: ResearchState) -> dict:
    logger.info("Translation node starting")
    start_time = time.time()
    try:
        language = state.get("language", "English")
        if language.lower() == "english":
            logger.info("Language is English — skipping translation")
            return {
                "status": WorkflowStatus.TRANSLATED,
                "current_agent": "output",
                "execution_log": _log_entry(state, "translation")
            }
        with track_agent_duration("translation"):
            translated = run_translation(state["reviewed_report"], language)
        duration = time.time() - start_time
        logger.info("Translation node complete", duration_seconds=round(duration, 3))
        return {
            "reviewed_report": translated,
            "status": WorkflowStatus.TRANSLATED,
            "current_agent": "output",
            "execution_log": _log_entry(state, "translation")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.warning("Translation node failed — continuing", error=str(e), duration_seconds=round(duration, 3))
        return {
            "status": WorkflowStatus.TRANSLATED,
            "current_agent": "output"
        }


def evaluator_node(state: ResearchState) -> dict:
    logger.info("Evaluator node starting")
    start_time = time.time()
    try:
        with track_agent_duration("evaluator"):
            scores = run_evaluation(state["final_report"], state["topic"])
        duration = time.time() - start_time
        logger.info("Evaluator node complete", duration_seconds=round(duration, 3))
        return {
            "evaluation_scores": scores,
            "status": WorkflowStatus.EVALUATED,
            "current_agent": "done",
            "end_time": datetime.utcnow().isoformat(),
            "execution_log": _log_entry(state, "evaluator")
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error("Evaluator node failed", error=str(e), duration_seconds=round(duration, 3))
        return {
            "evaluation_scores": {},
            "status": WorkflowStatus.EVALUATED,
            "error": str(e)
        }


def build_graph():
    workflow = StateGraph(ResearchState)

    workflow.add_node("research", research_node)
    workflow.add_node("analysis", analysis_node)
    workflow.add_node("review", review_node)
    workflow.add_node("citation", citation_node)
    workflow.add_node("translation", translation_node)
    workflow.add_node("output", output_node)
    workflow.add_node("evaluator", evaluator_node)

    workflow.set_entry_point("research")

    workflow.add_conditional_edges("research", should_proceed, {
        "analysis": "analysis", END: END
    })
    workflow.add_conditional_edges("analysis", should_proceed, {
        "review": "review", END: END
    })
    workflow.add_conditional_edges("review", should_proceed, {
        "citation": "citation", END: END
    })
    workflow.add_conditional_edges("citation", should_proceed, {
        "translation": "translation", END: END
    })
    workflow.add_conditional_edges("translation", should_proceed, {
        "output": "output", END: END
    })

    workflow.add_edge("output", "evaluator")
    workflow.add_edge("evaluator", END)

    checkpointer = get_checkpointer()
    logger.info("Graph compiled with nodes count", count=7)
    return workflow.compile(checkpointer=checkpointer)
