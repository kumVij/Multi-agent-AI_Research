# services/tools/registry.py
import logging
from typing import Dict, List, Any
from services.tools.search import SearchTool
from services.tools.file_ops import FileReadTool
from services.tools.summarizer import SummarizerTool

logger = logging.getLogger("enterprise_ai.services.tools.registry")

# ── Tool instances ────────────────────────────────────────────────────────────
_search_tool = SearchTool()
_file_tool = FileReadTool()
_summarizer_tool = SummarizerTool()

# ── Registry ──────────────────────────────────────────────────────────────────
_registry: Dict[str, Dict] = {
    "web_search": {
        "tool": _search_tool,
        "description": "Search the internet for current information",
        "tags": ["research", "fact_check", "citation"]
    },
    "file_read": {
        "tool": _file_tool,
        "description": "Read content from local files",
        "tags": ["research", "rag"]
    },
    "summarizer": {
        "tool": _summarizer_tool,
        "description": "Summarize long text into key points",
        "tags": ["analysis", "writer"]
    }
}


def get_tools_for_agent(agent_type: str) -> List[Any]:
    """Return list of tool instances tagged for this agent type."""
    tools = [
        entry["tool"]
        for entry in _registry.values()
        if agent_type in entry.get("tags", [])
    ]
    logger.info("Tools for agent '%s': %d tools", agent_type, len(tools))
    return tools


def get_all_tools() -> Dict[str, Dict]:
    return _registry


def register_tool(name: str, tool: Any, description: str, tags: List[str]):
    _registry[name] = {
        "tool": tool,
        "description": description,
        "tags": tags
    }
    logger.info("Tool registered: %s tags=%s", name, tags)