from dotenv import load_dotenv
load_dotenv()

from rag.loader import build_vectorstore

def get_relevant_context(query: str) -> str:
    try:
        vectorstore = build_vectorstore()
        retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant context found in local documents."
        return "\n\n".join([doc.page_content for doc in docs])
    except Exception as e:
        print(f"[RAG] Retrieval failed: {e}")
        return "No local context available."