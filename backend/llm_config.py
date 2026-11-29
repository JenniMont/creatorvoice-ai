import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables from the project root
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)


def get_llm() -> ChatGroq:
    """Create and return the configured LLM."""

    api_key = os.getenv("GROQ_API_KEY")
    model_name = os.getenv("GROQ_MODEL")

    if not api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    if not model_name:
        raise ValueError("GROQ_MODEL is not configured.")

    return ChatGroq(
        api_key=api_key,
        model=model_name,
        temperature=0.3,
        max_retries=2,
        timeout=60
    )