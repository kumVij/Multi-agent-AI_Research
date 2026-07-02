import os
import time
from dotenv import load_dotenv
load_dotenv()

import autogen

def review_report(draft: str, llm_config: dict) -> str:

    groq_config = {
        "config_list": [
            {
                "model": "llama-3.3-70b-versatile",
                "api_key": os.getenv("GROQ_API_KEY"),
                "base_url": "https://api.groq.com/openai/v1",
                "api_type": "openai",
            }
        ],
        "temperature": 0.3,
    }

    critic = autogen.AssistantAgent(
        name="Critic",
        system_message="""You are a strict report critic.
        The user will send you a report. Read it carefully and list specific problems:
        factual gaps, unclear sections, missing context, weak conclusions.
        Always reference the actual content of the report in your feedback.
        End your review with ISSUES_FOUND or NO_ISSUES.""",
        llm_config=groq_config
    )

    user_proxy = autogen.UserProxyAgent(
        name="Coordinator",
        human_input_mode="NEVER",
        max_consecutive_auto_reply=2,
        is_termination_msg=lambda msg: "ISSUES_FOUND" in msg.get("content", "") or "NO_ISSUES" in msg.get("content", ""),
        code_execution_config=False
    )

    # send the draft directly and explicitly
    message = f"""Please review the following report and provide specific feedback:

---BEGIN REPORT---
{draft}
---END REPORT---

List what is good, what is missing, and what can be improved."""

    user_proxy.initiate_chat(
        critic,
        message=message,
        max_turns=2
    )

    # extract all assistant messages and build reviewed report
    chat_history = user_proxy.chat_messages[critic]
    
    assistant_messages = [
        msg["content"] for msg in chat_history
        if msg.get("role") == "assistant" and msg.get("content")
    ]

    if assistant_messages:
        feedback = "\n\n".join(assistant_messages)
        # return original draft with feedback appended
        reviewed = f"{draft}\n\n---\n## Reviewer Feedback\n\n{feedback}"
        return reviewed
    
    # fallback — return draft unchanged
    print("[AutoGen] Could not extract review feedback, passing draft through.")
    return draft