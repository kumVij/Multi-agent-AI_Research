# services/rag/retriever.py
import logging
from services.rag.loader import build_vectorstore
from core.exceptions import RAGError

logger = logging.getLogger("enterprise_ai.services.rag.retriever")

_vectorstore = None


def _get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = build_vectorstore()
    return _vectorstore


def get_relevant_context(query: str, k: int = 4) -> str:
    """Retrieve top-k relevant chunks for a query."""
    try:
        vectorstore = _get_vectorstore()
        retriever = vectorstore.as_retriever(search_kwargs={"k": k})
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant context found in local documents."
        context = "\n\n".join([doc.page_content for doc in docs])
        logger.info("Retrieved %d chunks for query: %s", len(docs), query)
        return context
    except Exception as e:
        logger.warning("RAG retrieval failed: %s — continuing without context", e)
        return "No local context available."