import os
import datetime
from dotenv import load_dotenv
load_dotenv()

from phi.agent import Agent
from phi.model.openai import OpenAIChat

def polish_and_save(report: str, topic: str) -> str:

    agent = Agent(
        model=OpenAIChat(
            id="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
        ),
        instructions=[
            "You are a final editor.",
            "Polish the report the user sends you — fix formatting, ensure consistency, remove redundancy.",
            "Return the polished report text only in markdown format.",
            "Do not ask for clarification. Just polish whatever text is given to you.",
        ],
        show_tool_calls=False,
        markdown=True
    )

    os.makedirs("outputs", exist_ok=True)
    filename = f"report_{topic.replace(' ', '_')}_{datetime.date.today()}.md"
    filepath = f"outputs/{filename}"

    # pass report directly and clearly
    prompt = f"""Polish the following report. Fix formatting, improve clarity, remove redundancy. Return the full improved report in markdown.

REPORT TO POLISH:
{report}"""

    response = agent.run(prompt)

    # handle different response types across phidata versions
    if hasattr(response, 'content') and response.content:
        polished_text = response.content
    elif hasattr(response, 'messages') and response.messages:
        polished_text = response.messages[-1].content
    else:
        # phidata agent did not return usable content — save the reviewed report as-is
        print("[PhiData] Could not extract polished content, saving reviewed report as final output.")
        polished_text = report

    with open(filepath, "w") as f:
        f.write(polished_text)

    print(f"\n[PhiData] Report saved to {filepath}")
    return polished_text