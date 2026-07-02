from agents.base import BaseAgent
from config.settings import settings
import autogen
import json

class EvaluatorAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="evaluator")

    def execute(self, report: str, topic: str) -> dict:
        groq_config = settings.groq_llm_config

        evaluator = autogen.AssistantAgent(
            name="Evaluator",
            system_message="""You are a report quality evaluator.
            Score the report on these dimensions (1-10 each):
            - Accuracy: are claims factually correct?
            - Completeness: does it cover the topic thoroughly?
            - Clarity: is it easy to understand?
            - Structure: is it well organized?
            - Relevance: does it answer the topic directly?

            Return ONLY a JSON object like this:
            {
                "accuracy": 8,
                "completeness": 7,
                "clarity": 9,
                "structure": 8,
                "relevance": 9,
                "overall": 8.2,
                "summary": "one sentence assessment"
            }
            End with EVALUATION_COMPLETE.""",
            llm_config=groq_config
        )

        coordinator = autogen.UserProxyAgent(
            name="Coordinator",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=1,
            is_termination_msg=lambda msg: "EVALUATION_COMPLETE" in msg.get("content", ""),
            code_execution_config=False
        )

        coordinator.initiate_chat(
            evaluator,
            message=f"Evaluate this report about '{topic}':\n\n{report}",
            max_turns=1
        )

        history = coordinator.chat_messages[evaluator]
        messages = [
            msg["content"] for msg in history
            if msg.get("role") == "assistant" and msg.get("content")
        ]

        if messages:
            content = messages[-1]
            try:
                start = content.find("{")
                end = content.rfind("}") + 1
                scores = json.loads(content[start:end])
                return scores
            except Exception:
                pass

        return {"overall": 0, "summary": "Evaluation failed"}


def run_evaluation(report: str, topic: str) -> dict:
    agent = EvaluatorAgent()
    return agent.run_with_retry(report, topic)
