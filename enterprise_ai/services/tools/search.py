# services/tools/search.py
import time
import logging
from crewai.tools import BaseTool
from duckduckgo_search import DDGS
from core.exceptions import AgentExecutionError

logger = logging.getLogger("enterprise_ai.services.tools.search")


class SearchTool(BaseTool):
    name: str = "Search the internet"
    description: str = (
        "Search the internet for current information about a topic. "
        "Input must be a plain text search query string."
    )

    def _run(self, query: str) -> str:
        try:
            logger.info("Search started: %s", query)
            time.sleep(1)
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))
            if not results:
                return "No search results found."
            output = ""
            for r in results:
                output += f"Title: {r['title']}\nSummary: {r['body']}\nURL: {r['href']}\n\n"
            logger.info("Search completed: %d results for '%s'", len(results), query)
            return output
        except Exception as e:
            logger.error("Search failed: %s", e)
            raise AgentExecutionError(f"Search tool failed: {e}")