# agents/job_search/agent.py
import logging
from crewai import Agent, Task, Crew, Process, LLM
from agents.base import BaseAgent
from services.tools.job_search import JobSearchTool, GovernmentJobSearchTool
from services.tools.scraper import WebScraperTool
from config.settings import settings

logger = logging.getLogger("enterprise_ai.agents.job_search")


class JobSearchAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="job_search")
        self.llm = LLM(
            model=f"groq/{settings.default_model}",
            temperature=0.2
        )

    def execute(self, query: str, search_type: str = "company") -> str:
        """
        search_type: 'company' | 'government' | 'general'
        """

        # select tools based on search type
        if search_type == "government":
            tools = [GovernmentJobSearchTool(), WebScraperTool()]
            searcher_role = "Government Job Search Specialist"
            searcher_goal = (
                "Find accurate and current Indian government job openings "
                "with complete details about eligibility, last date, and apply links"
            )
            searcher_backstory = (
                "You are an expert in finding Indian government jobs. "
                "You know all major portals — UPSC, SSC, IBPS, Railways, State PSCs. "
                "You always verify job details before reporting them."
            )
        else:
            tools = [JobSearchTool(), WebScraperTool()]
            searcher_role = "Corporate Job Search Specialist"
            searcher_goal = (
                f"Find current job openings matching: {query}. "
                "Include job title, location, experience required, "
                "salary if available, and direct apply link."
            )
            searcher_backstory = (
                "You are an expert recruiter who finds accurate job listings. "
                "You search multiple sources and verify information before reporting."
            )

        # agent 1 — finds jobs
        searcher = Agent(
            role=searcher_role,
            goal=searcher_goal,
            backstory=searcher_backstory,
            tools=tools,
            llm=self.llm,
            verbose=True,
            max_iter=4
        )

        # agent 2 — formats results
        formatter = Agent(
            role="Job Listing Formatter",
            goal="Format job listings into a clean, readable structured format",
            backstory=(
                "You take raw job search results and format them clearly. "
                "You organize jobs by relevance and present key information "
                "in a scannable format."
            ),
            llm=self.llm,
            verbose=True,
            max_iter=2
        )

        # task 1 — search
        if search_type == "government":
            search_description = f"""
            Search for Indian government job openings matching: {query}

            For each job found, try to find:
            1. Job title and department/organization
            2. Number of vacancies
            3. Eligibility (education, age limit)
            4. Last date to apply
            5. Official notification or apply link
            6. Exam date if mentioned

            Search at least 3 different sources.
            Focus on 2025-2026 openings only.
            """
        else:
            search_description = f"""
            Search for job openings matching: {query}

            For each job found, find:
            1. Job title and company name
            2. Location (city/remote)
            3. Experience required
            4. Key skills required
            5. Salary range (if mentioned)
            6. Direct apply link or careers page URL
            7. Posted date (if available)

            Search the company careers page directly if possible.
            Focus on currently open positions only.
            """

        search_task = Task(
            description=search_description,
            expected_output=(
                "A detailed list of job openings with all available "
                "details for each position"
            ),
            agent=searcher
        )

        # task 2 — format
        format_task = Task(
            description="""
            Take the job search results and format them as a clean report:

            ## Job Openings Found

            For each job create a card like this:
            ---
            **Job Title** | Company/Department
            📍 Location | 💼 Experience | 💰 Salary (if available)
            📅 Last Date: | 🔗 Apply: URL
            **Requirements:** key skills or eligibility
            ---

            At the end add:
            ## Summary
            - Total jobs found: X
            - Best matches: list top 3
            - Quick apply links: list all URLs
            """,
            expected_output=(
                "A formatted markdown report of all job openings "
                "with apply links and key details"
            ),
            agent=formatter,
            context=[search_task]
        )

        crew = Crew(
            agents=[searcher, formatter],
            tasks=[search_task, format_task],
            process=Process.sequential,
            verbose=True
        )

        result = crew.kickoff(inputs={"query": query})
        return str(result)


def run_job_search(query: str, search_type: str = "company") -> str:
    agent = JobSearchAgent()
    return agent.run_with_retry(query, search_type)