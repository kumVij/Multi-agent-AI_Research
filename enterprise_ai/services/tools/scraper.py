# services/tools/scraper.py
import logging
import requests
from bs4 import BeautifulSoup
from crewai.tools import BaseTool
from core.exceptions import ToolException

logger = logging.getLogger("enterprise_ai.tools.scraper")


class WebScraperTool(BaseTool):
    name: str = "Scrape a webpage for job listings"
    description: str = (
        "Visit a URL and extract job listing content from it. "
        "Input must be a valid URL string starting with http or https."
    )

    def _run(self, url: str) -> str:
        try:
            if not url.startswith("http"):
                return f"Invalid URL: {url}"

            logger.info("Scraping URL: %s", url)
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            }

            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # remove noise
            for tag in soup(["script", "style", "nav",
                              "footer", "header", "aside"]):
                tag.decompose()

            # extract clean text
            text = soup.get_text(separator="\n", strip=True)

            # limit output size
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            clean_text = "\n".join(lines[:100])

            logger.info("Scraped %d lines from %s", len(lines), url)
            return clean_text[:3000]

        except requests.exceptions.Timeout:
            return f"Timeout accessing {url}"
        except requests.exceptions.HTTPError as e:
            return f"HTTP error accessing {url}: {e}"
        except Exception as e:
            logger.error("Scraping failed for %s: %s", url, e)
            raise ToolException("scraper", str(e))