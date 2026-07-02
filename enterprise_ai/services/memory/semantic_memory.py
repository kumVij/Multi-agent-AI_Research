# services/memory/semantic_memory.py
import logging
from typing import List, Dict
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from config.settings import settings

logger = logging.getLogger("enterprise_ai.memory.semantic")


class SemanticMemory:

    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model
        )
        self.store = Chroma(
            collection_name="agent_memory",
            embedding_function=self.embeddings,
            persist_directory="memory_db"
        )

    def remember(self, session_id: str, topic: str, report: str):
        try:
            doc = Document(
                page_content=report[:2000],  # limit size
                metadata={"session_id": session_id, "topic": topic}
            )
            self.store.add_documents([doc])
            logger.info("Stored memory for topic: %s", topic)
        except Exception as e:
            logger.warning("Failed to store memory: %s", e)

    def recall(self, query: str, k: int = 3) -> List[Dict]:
        try:
            results = self.store.similarity_search(query, k=k)
            return [
                {
                    "topic": doc.metadata.get("topic"),
                    "content": doc.page_content[:500],
                    "session_id": doc.metadata.get("session_id")
                }
                for doc in results
            ]
        except Exception as e:
            logger.warning("Semantic recall failed: %s", e)
            return []


semantic_memory = SemanticMemory()