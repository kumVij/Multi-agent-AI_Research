# services/rag/loader.py
import os
import logging
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from config.settings import settings
from core.exceptions import RAGError

logger = logging.getLogger("enterprise_ai.services.rag.loader")


def build_vectorstore():
    """Load documents, chunk, embed and store in ChromaDB."""
    try:
        os.makedirs(settings.docs_dir, exist_ok=True)

        loader = PyPDFDirectoryLoader(settings.docs_dir)
        documents = loader.load()

        embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model
        )

        if not documents:
            logger.warning("No documents in %s — building empty vectorstore", settings.docs_dir)
            return Chroma(
                embedding_function=embeddings,
                persist_directory=settings.chroma_persist_dir
            )

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )
        chunks = splitter.split_documents(documents)
        logger.info("Chunked %d documents into %d chunks", len(documents), len(chunks))

        vectorstore = Chroma.from_documents(
            chunks,
            embeddings,
            persist_directory=settings.chroma_persist_dir
        )
        logger.info("Vectorstore built with %d chunks", len(chunks))
        return vectorstore

    except Exception as e:
        logger.error("Failed to build vectorstore: %s", e)
        raise RAGError(f"Vectorstore build failed: {e}")