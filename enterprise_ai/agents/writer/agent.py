# agents/writer/agent.py — PhiData writer agent
import os
import datetime
import logging

from phi.agent import Agent
from phi.model.openai import OpenAIChat

from config.settings import settings
from agents.base import BaseAgent

logger = logging.getLogger("enterprise_ai.agents.writer")


class WriterAgent(BaseAgent):
    """PhiData-powered final editor / polish agent."""

    def __init__(self):
        super().__init__(name="writer")

    def execute(self, report: str, topic: str) -> str:
        agent = Agent(
            model=OpenAIChat(
                id=settings.default_model,
                api_key=settings.groq_api_key,
                base_url=settings.groq_base_url,
            ),
            instructions=[
                "You are a final editor.",
                "Polish the report the user sends you — fix formatting, ensure consistency, remove redundancy.",
                "Return the polished report text only in markdown format.",
                "Do not ask for clarification. Just polish whatever text is given to you.",
            ],
            show_tool_calls=False,
            markdown=True,
        )

        os.makedirs("outputs", exist_ok=True)
        filename = f"report_{topic.replace(' ', '_')}_{datetime.date.today()}.md"
        filepath = os.path.join("outputs", filename)

        prompt = f"""Polish the following report. Fix formatting, improve clarity, remove redundancy. Return the full improved report in markdown.

REPORT TO POLISH:
{report}"""

        response = agent.run(prompt)

        # handle different response types across phidata versions
        if hasattr(response, "content") and response.content:
            polished_text = response.content
        elif hasattr(response, "messages") and response.messages:
            polished_text = response.messages[-1].content
        else:
            logger.warning("Could not extract polished content, saving reviewed report as final output.")
            polished_text = report

        with open(filepath, "w") as f:
            f.write(polished_text)

        logger.info("Report saved to %s", filepath)
        return polished_text


# ── Module-level convenience ──────────────────────────────────────────────────

_agent = WriterAgent()


def run_polish(report: str, topic: str) -> str:
    """Polish and save the report with retry logic."""
    return _agent.run_with_retry(report, topic)
