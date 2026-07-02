# services/tools/job_search.py
import time
import logging
from duckduckgo_search import DDGS
from crewai.tools import BaseTool
from core.exceptions import ToolException

logger = logging.getLogger("enterprise_ai.tools.job_search")


class JobSearchTool(BaseTool):
    name: str = "Search for job openings"
    description: str = (
        "Search for job openings at a specific company or category. "
        "Input must be a plain text search query like "
        "'TCS software engineer jobs 2026' or "
        "'Indian government jobs for graduates 2026'."
    )

    def _run(self, query: str) -> str:
        try:
            logger.info("Job search: %s", query)
            time.sleep(1)

            results = []
            with DDGS() as ddgs:
                # search general web
                web_results = list(ddgs.text(query, max_results=8))
                results.extend(web_results)

                # search news for latest postings
                news_results = list(ddgs.news(query, max_results=5))
                results.extend(news_results)

            if not results:
                return "No job listings found."

            output = f"## Job Search Results for: {query}\n\n"
            for r in results:
                output += f"**{r.get('title', 'No title')}**\n"
                output += f"Summary: {r.get('body', r.get('excerpt', 'No description'))}\n"
                output += f"URL: {r.get('href', r.get('url', 'No URL'))}\n\n"

            return output

        except Exception as e:
            logger.error("Job search failed: %s", e)
            raise ToolException("job_search", str(e))


class GovernmentJobSearchTool(BaseTool):
    name: str = "Search for government job openings"
    description: str = (
        "Search specifically for Indian government job openings. "
        "Input must be a plain text query like "
        "'SSC CGL 2026 notification' or "
        "'UPSC civil services 2026' or "
        "'railway jobs 2026 for graduates'."
    )

    # trusted government job portals
    GOV_SITES = [
        "sarkariresult.com",
        "naukri.com/government-jobs",
        "rojgarresult.com",
        "sarkariexam.com",
        "upsc.gov.in",
        "ssc.nic.in",
        "ibps.in",
        "rrbcdg.gov.in"
    ]

    def _run(self, query: str) -> str:
        try:
            logger.info("Government job search: %s", query)
            time.sleep(1)

            # add government-specific terms to query
            gov_query = f"{query} site:gov.in OR sarkari result 2026"

            with DDGS() as ddgs:
                results = list(ddgs.text(gov_query, max_results=10))

            if not results:
                # fallback without site restriction
                with DDGS() as ddgs:
                    results = list(ddgs.text(
                        f"government jobs India {query} 2026",
                        max_results=10
                    ))

            if not results:
                return "No government job listings found."

            output = f"## Government Job Results: {query}\n\n"
            for r in results:
                output += f"**{r.get('title', 'No title')}**\n"
                output += f"Details: {r.get('body', 'No description')}\n"
                output += f"Apply/More Info: {r.get('href', 'No URL')}\n\n"

            return output

        except Exception as e:
            logger.error("Government job search failed: %s", e)
            raise ToolException("gov_job_search", str(e))