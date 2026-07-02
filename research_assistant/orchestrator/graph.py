# orchestrator/graph.py
from dotenv import load_dotenv
load_dotenv()
from typing import TypedDict
from langgraph.graph import StateGraph, END
from research.crew import run_research_crew
from review.autogen_review import review_report
from output.phi_agent import polish_and_save
from config import LLM_CONFIG

class ResearchState(TypedDict):
    topic: str
    draft_report: str
    reviewed_report: str
    final_report: str
    status: str

# --- nodes ---

def research_node(state: ResearchState) -> dict:
    print("\n[STEP 1] Running CrewAI research + writing...")
    draft = run_research_crew(state["topic"])
    return {"draft_report": draft, "status": "drafted"}

def review_node(state: ResearchState) -> dict:
    print("\n[STEP 2] Running AutoGen review...")
    reviewed = review_report(state["draft_report"], LLM_CONFIG)
    return {"reviewed_report": reviewed, "status": "reviewed"}

def output_node(state: ResearchState) -> dict:
    print("\n[STEP 3] Running PhiData polish + save...")
    final = polish_and_save(state["reviewed_report"], state["topic"])
    return {"final_report": final, "status": "complete"}

def should_proceed(state: ResearchState) -> str:
    if state["status"] == "drafted":
        return "review"
    if state["status"] == "reviewed":
        return "output"
    return END

# --- build graph ---

def build_graph():
    workflow = StateGraph(ResearchState)

    workflow.add_node("research", research_node)
    workflow.add_node("review", review_node)
    workflow.add_node("output", output_node)

    workflow.set_entry_point("research")

    workflow.add_conditional_edges("research", should_proceed, {
        "review": "review"
    })
    workflow.add_conditional_edges("review", should_proceed, {
        "output": "output"
    })
    workflow.add_edge("output", END)

    return workflow.compile()