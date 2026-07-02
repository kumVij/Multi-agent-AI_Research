# services/tools/summarizer.py
import logging
from crewai.tools import BaseTool
from core.exceptions import ToolException

logger = logging.getLogger("enterprise_ai.services.tools.summarizer")


class SummarizerTool(BaseTool):
    name: str = "Summarize text"
    description: str = (
        "Summarize a long piece of text into key points. "
        "Input must be the text string to summarize."
    )

    def _run(self, text: str) -> str:
        try:
            if not text or not text.strip():
                return "No text provided to summarize."
            # return first 500 chars as a simple extractive summary
            # in production replace with an LLM call
            sentences = text.split(". ")
            summary = ". ".join(sentences[:5])
            logger.info("Summarized %d chars to %d chars", len(text), len(summary))
            return summary
        except Exception as e:
            logger.error("Summarizer failed: %s", e)
            raise ToolException("summarizer", str(e))