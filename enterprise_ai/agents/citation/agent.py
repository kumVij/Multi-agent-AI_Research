# agents/citation/agent.py
import logging
import autogen
from agents.base import BaseAgent
from config.settings import settings

logger = logging.getLogger("enterprise_ai.agents.citation")


class CitationAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="citation")

    def execute(self, report: str) -> str:
        groq_config = settings.groq_llm_config
        #groq_config = settings.groq_fast_llm_config


        agent = autogen.AssistantAgent(
            name="CitationAgent",
            system_message="""You are a citations specialist.
            Review the report and:
            - Add [Source needed] tags where claims need citations
            - Add a ## References section at the END of the report
            - List each reference as: [1] Title — URL (if available)
            - If no URL is available write: [1] Source: web search result
            Return the full report with citations AND a References section.
            End with CITATIONS_COMPLETE.""",
            llm_config=groq_config
        )

        coordinator = autogen.UserProxyAgent(
            name="Coordinator",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=2,
            is_termination_msg=lambda msg: "CITATIONS_COMPLETE" in msg.get("content", ""),
            code_execution_config=False
        )

        coordinator.initiate_chat(
            agent,
            message=f"Add citations to this report:\n\n{report}",
            max_turns=2
        )

        history = coordinator.chat_messages[agent]
        messages = [
            msg["content"] for msg in history
            if msg.get("role") == "assistant" and msg.get("content")
        ]

        if messages:
            return "\n\n".join(messages)

        logger.warning("Citation agent returned no output, passing report through")
        return report


def run_citation(report: str) -> str:
    agent = CitationAgent()
    return agent.run_with_retry(report)