# agents/research/agent.py — CrewAI research crew
import uuid
import logging
# research/agent.py imports these — both missing
# pyrefly: ignore [missing-import]
from services.tools.search import SearchTool
# pyrefly: ignore [missing-import]
from services.rag.retriever import get_relevant_context
from crewai import Agent, Task, Crew, Process, LLM

from config.settings import settings
from agents.base import BaseAgent
from agents.research.tasks import (
    research_task_description,
    RESEARCH_EXPECTED_OUTPUT,
    WRITING_TASK_DESCRIPTION,
    WRITING_EXPECTED_OUTPUT,
)
from services.rag.retriever import get_relevant_context
from services.tools.registry import get_tools_for_agent
from services.memory.semantic_memory import semantic_memory

logger = logging.getLogger("enterprise_ai.agents.research")

# ── LLM instance ─────────────────────────────────────────────────────────────
llm = LLM(
    model=f"groq/{settings.default_model}",
    temperature=settings.llm_temperature,
)



class ResearchAgent(BaseAgent):
    """CrewAI-powered research + writing crew."""

    def __init__(self):
        super().__init__(name="research_crew")

    def execute(self, topic: str) -> str:
        try:
            from services.memory.semantic_memory import semantic_memory
            past_research = semantic_memory.recall(topic)
            past_context = ""
            if past_research:
                past_context = f"\n\nRelated past research on similar topics:\n{past_research[0]['content']}"
            logger.info("Found past research for topic: %s", topic)
        except Exception as e:
            logger.warning("Semantic memory recall failed: %s — continuing", e)
            past_context = ""
        
        local_context = get_relevant_context(topic)
        
        # before researching, check if we did similar research before
        past_research = semantic_memory.recall(topic)
        if past_research:
            local_context += f"\n\nRelated past research:\n{past_research[0]['content']}"

        researcher = Agent(
            role="Senior Research Analyst",
            goal=f"Find comprehensive and accurate information about {topic}",
            backstory="You are an expert at finding and summarizing information.",
            tools=get_tools_for_agent("research"),
            llm=llm,
            verbose=True,
            max_iter=3,
        )

        writer = Agent(
            role="Technical Report Writer",
            goal="Write a clear, structured research report based on gathered information",
            backstory="You write detailed, accurate technical reports.",
            llm=llm,
            verbose=True,
            max_iter=2,
        )

        research_task = Task(
            description=research_task_description(topic, local_context),
            expected_output=RESEARCH_EXPECTED_OUTPUT,
            agent=researcher,
        )

        writing_task = Task(
            description=WRITING_TASK_DESCRIPTION,
            expected_output=WRITING_EXPECTED_OUTPUT,
            agent=writer,
            context=[research_task],
        )

        crew = Crew(
            agents=[researcher, writer],
            tasks=[research_task, writing_task],
            process=Process.sequential,
            verbose=True,
        )

        result = crew.kickoff(inputs={"topic": topic})
        output = str(result)
        try:
            from services.memory.semantic_memory import semantic_memory
            semantic_memory.remember(
                session_id=str(uuid.uuid4()),
                topic=topic,
                report=output
            )
        except Exception as e:
            logger.warning("Semantic memory store failed: %s — continuing", e)

        return output


# ── Module-level convenience function ─────────────────────────────────────────

_agent = ResearchAgent()


def run_research(topic: str) -> str:
    """Run the full research crew with retry logic."""
    return _agent.run_with_retry(topic)
