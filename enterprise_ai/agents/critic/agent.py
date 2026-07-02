# agents/critic/agent.py — AutoGen critic agents
import logging
import autogen

from config.settings import settings
from agents.base import BaseAgent

logger = logging.getLogger("enterprise_ai.agents.critic")


class CriticAgent(BaseAgent):
    """AutoGen-based critic agent for report review."""

    def __init__(self):
        super().__init__(name="critic")

    def execute(self, draft: str) -> str:
        groq_config = settings.groq_llm_config

        critic = autogen.AssistantAgent(
            name="Critic",
            system_message="""You are a strict report critic.
            The user will send you a report. Read it carefully and list specific problems:
            factual gaps, unclear sections, missing context, weak conclusions.
            Always reference the actual content of the report in your feedback.
            End your review with ISSUES_FOUND or NO_ISSUES.""",
            llm_config=groq_config,
        )

        user_proxy = autogen.UserProxyAgent(
            name="Coordinator",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=2,
            is_termination_msg=lambda msg: (
                "ISSUES_FOUND" in msg.get("content", "")
                or "NO_ISSUES" in msg.get("content", "")
            ),
            code_execution_config=False,
        )

        message = f"""Please review the following report and provide specific feedback:

---BEGIN REPORT---
{draft}
---END REPORT---

List what is good, what is missing, and what can be improved."""

        user_proxy.initiate_chat(critic, message=message, max_turns=2)

        # extract all assistant messages and build reviewed report
        chat_history = user_proxy.chat_messages[critic]
        assistant_messages = [
            msg["content"]
            for msg in chat_history
            if msg.get("role") == "assistant" and msg.get("content")
        ]

        if assistant_messages:
            feedback = "\n\n".join(assistant_messages)
            reviewed = f"{draft}\n\n---\n## Reviewer Feedback\n\n{feedback}"
            return reviewed

        logger.warning("Could not extract review feedback, passing draft through.")
        return draft


# ── Module-level convenience ──────────────────────────────────────────────────

_agent = CriticAgent()


def run_review(draft: str) -> str:
    """Run the critic review with retry logic."""
    return _agent.run_with_retry(draft)
