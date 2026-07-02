import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = "gpt-4o"

LLM_CONFIG = {
    "model": MODEL,
    "api_key": OPENAI_API_KEY,
    "temperature": 0.3
}