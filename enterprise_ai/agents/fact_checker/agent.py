# fact_checker/agent.py
import os
import logging
import autogen
from agents.base import BaseAgent
from config.settings import settings

logger = logging.getLogger("enterprise_ai.agents.fact_checker")


class FactCheckerAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="fact_checker")

    def execute(self, report: str) -> str:
        groq_config = settings.groq_llm_config

        checker = autogen.AssistantAgent(
            name="FactChecker",
            system_message="""You are a fact-checking specialist.
            Review the report and identify:
            - Unsupported or unverified claims
            - Potentially misleading statements
            - Logical inconsistencies
            - Areas needing citations
            Be specific — reference exact sentences.
            End with FACT_CHECK_COMPLETE.""",
            llm_config=groq_config
        )

        coordinator = autogen.UserProxyAgent(
            name="Coordinator",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=2,
            is_termination_msg=lambda msg: "FACT_CHECK_COMPLETE" in msg.get("content", ""),
            code_execution_config=False
        )

        coordinator.initiate_chat(
            checker,
            message=f"Fact-check this report:\n\n{report}",
            max_turns=2
        )

        history = coordinator.chat_messages[checker]
        messages = [
            msg["content"] for msg in history
            if msg.get("role") == "assistant" and msg.get("content")
        ]

        if messages:
            fact_check_result = "\n\n".join(messages)
            return f"{report}\n\n---\n## Fact Check Results\n\n{fact_check_result}"

        logger.warning("Fact checker returned no output")
        return report


def run_fact_check(report: str) -> str:
    agent = FactCheckerAgent()
    return agent.run_with_retry(report)