# agents/research/tasks.py — research task definitions


def research_task_description(topic: str, local_context: str) -> str:
    """Return the research task prompt."""
    return f"""
    Research the topic: {topic}

    Additional context from local documents:
    {local_context}

    Find:
    1. What it is and core concepts
    2. Current state and recent developments
    3. Key use cases
    4. Limitations or challenges
    Keep your response concise and focused.
    """


RESEARCH_EXPECTED_OUTPUT = """A detailed research summary under 500 words that includes:
- Specific version numbers or recent releases if available
- At least 2 concrete real-world company use cases with names
- Specific technical details, not general descriptions
- Recent developments from the last 12 months"""

WRITING_TASK_DESCRIPTION = """
Using the research summary, write a structured report with these sections:
- Executive Summary
- Core Concepts
- Use Cases
- Challenges
- Conclusion
Keep each section brief.
"""

WRITING_EXPECTED_OUTPUT = "A structured report in markdown format under 600 words"
