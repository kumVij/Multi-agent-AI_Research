import time
from dotenv import load_dotenv
load_dotenv()

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import BaseTool
from duckduckgo_search import DDGS
from rag.retriever import get_relevant_context

llm = LLM(model="groq/llama-3.3-70b-versatile", temperature=0.3)

class SearchTool(BaseTool):
    name: str = "Search the internet"
    description: str = "Search the internet for information about a topic. Input should be a search query string."

    def _run(self, query: str) -> str:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))
            output = ""
            for r in results:
                output += f"Title: {r['title']}\nSummary: {r['body']}\nURL: {r['href']}\n\n"
            return output if output else "No results found."
        except Exception as e:
            return f"Search failed: {str(e)}"

search_tool = SearchTool()

def run_research_crew(topic: str) -> str:
    local_context = get_relevant_context(topic)

    researcher = Agent(
        role="Senior Research Analyst",
        goal=f"Find comprehensive and accurate information about {topic}",
        backstory="You are an expert at finding and summarizing information.",
        tools=[search_tool],
        llm=llm,
        verbose=True,
        max_iter=3
    )

    writer = Agent(
        role="Technical Report Writer",
        goal="Write a clear, structured research report based on gathered information",
        backstory="You write detailed, accurate technical reports.",
        llm=llm,
        verbose=True,
        max_iter=2
    )

    research_task = Task(
        description=f"""
        Research the topic: {topic}

        Additional context from local documents:
        {local_context}

        Find:
        1. What it is and core concepts
        2. Current state and recent developments
        3. Key use cases
        4. Limitations or challenges
        Keep your response concise and focused.
        """,
        expected_output="A concise research summary with key points under 500 words",
        agent=researcher
    )

    writing_task = Task(
        description="""
        Using the research summary, write a structured report with these sections:
        - Executive Summary
        - Core Concepts
        - Use Cases
        - Challenges
        - Conclusion
        Keep each section brief.
        """,
        expected_output="A structured report in markdown format under 600 words",
        agent=writer,
        context=[research_task]
    )

    crew = Crew(
        agents=[researcher, writer],
        tasks=[research_task, writing_task],
        process=Process.sequential,
        verbose=True
    )

    for attempt in range(3):
        try:
            time.sleep(10)
            result = crew.kickoff(inputs={"topic": topic})
            return str(result)
        except Exception as e:
            err = str(e).lower()
            if "rate_limit" in err or "ratelimit" in err:
                wait = (attempt + 1) * 60
                print(f"\n[Rate limit] Waiting {wait}s before retry {attempt + 1}/3...")
                time.sleep(wait)
            else:
                raise e

    raise Exception("CrewAI failed after 3 retries")