import os
from pathlib import Path

from dotenv import load_dotenv

# This file lives in src/, the .env stays in the project root (one level up).
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

if __name__ == "__main__":
    print("OpenAI key found:", bool(os.getenv("OPENAI_API_KEY")))
    print("Cohere key found:", bool(os.getenv("COHERE_API_KEY")))