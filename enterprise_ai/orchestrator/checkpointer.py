# orchestrator/checkpointer.py — persistence layer
import logging
from langgraph.checkpoint.memory import MemorySaver

logger = logging.getLogger("enterprise_ai.orchestrator.checkpointer")


def get_checkpointer() -> MemorySaver:
    """Return a checkpointer for LangGraph state persistence.

    Currently uses in-memory persistence. Can be swapped to
    SqliteSaver or PostgresSaver for production durability.
    """
    logger.info("Initialising in-memory checkpointer")
    return MemorySaver()
