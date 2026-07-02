# agents/analysis/agent.py — AutoGen analysis agents
import os
import logging
import autogen

from config.settings import settings
from agents.base import BaseAgent

logger = logging.getLogger("enterprise_ai.agents.analysis")


class AnalysisAgent(BaseAgent):
    """AutoGen-based analysis agent for deeper data examination."""

    def __init__(self):
        super().__init__(name="analysis")

    def execute(self, content: str) -> str:
        groq_config = settings.groq_llm_config
        #groq_config = settings.groq_fast_llm_config


        analyst = autogen.AssistantAgent(
            name="Analyst",
            system_message="""You are a data and trends analyst.
            Examine the provided content and:
            - Identify key patterns and trends
            - ADD specific real-world examples where the report is vague
            - Strengthen weak sections with concrete data points
            - Return the IMPROVED report with your additions integrated
            Do not append a separate section — edit the existing content.
            End with ANALYSIS_COMPLETE.""",
            llm_config=groq_config,
        )

        coordinator = autogen.UserProxyAgent(
            name="Coordinator",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=2,
            is_termination_msg=lambda msg: "ANALYSIS_COMPLETE" in msg.get("content", ""),
            code_execution_config=False,
        )

        message = f"""Analyse the following content and provide structured insights:

---BEGIN CONTENT---
{content}
---END CONTENT---

End your response with ANALYSIS_COMPLETE."""

        coordinator.initiate_chat(analyst, message=message, max_turns=2)

        chat_history = coordinator.chat_messages[analyst]
        assistant_msgs = [
            msg["content"]
            for msg in chat_history
            if msg.get("role") == "assistant" and msg.get("content")
        ]

        if assistant_msgs:
            return "\n\n".join(assistant_msgs)

        logger.warning("Could not extract analysis output, returning original content.")
        return content


# ── Module-level convenience ──────────────────────────────────────────────────

_agent = AnalysisAgent()


def run_analysis(content: str) -> str:
    """Run analysis with retry logic."""
    return _agent.run_with_retry(content)
