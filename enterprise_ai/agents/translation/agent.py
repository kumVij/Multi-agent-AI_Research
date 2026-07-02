# agents/translation/agent.py
import os
import logging
from phi.agent import Agent
from phi.model.openai import OpenAIChat
from agents.base import BaseAgent
from config.settings import settings

logger = logging.getLogger("enterprise_ai.agents.translation")


class TranslationAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="translation")

    def execute(self, report: str, language: str = "Hindi") -> str:
        agent = Agent(
            model=OpenAIChat(
                id=settings.default_model,
                #id=settings.fast_model,
                api_key=settings.groq_api_key,
                base_url=settings.groq_base_url,
            ),
            instructions=[
                f"You are a professional translator.",
                f"Translate the report provided into {language}.",
                "Preserve all markdown formatting — headings, bullets, bold.",
                "Do not summarize. Translate the full content.",
                "Return only the translated report."
            ],
            markdown=True
        )

        response = agent.run(
            f"Translate this report into {language}:\n\n{report}"
        )

        if hasattr(response, "content") and response.content:
            return response.content
        elif hasattr(response, "messages") and response.messages:
            return response.messages[-1].content
        else:
            logger.warning("Translation returned no output, returning original")
            return report


def run_translation(report: str, language: str = "Hindi") -> str:
    agent = TranslationAgent()
    return agent.run_with_retry(report, language)