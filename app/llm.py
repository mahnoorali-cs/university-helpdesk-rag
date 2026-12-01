import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL")


def ask_llm(messages: list[dict], temperature: float = 0.2, max_retries: int = 3) -> str:
    """Send a chat to the LLM and return its reply as text."""
    if not API_KEY or not MODEL:
        raise RuntimeError("Set LLM_API_KEY and LLM_MODEL in your .env file.")

    for attempt in range(max_retries):
        response = requests.post(
            f"{BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={"model": MODEL, "messages": messages, "temperature": temperature},
            timeout=60,
        )
        if response.status_code == 429:          # rate limited: wait, then retry
            time.sleep(2 ** attempt * 2)
            continue
        if not response.ok:
            raise RuntimeError(f"API error {response.status_code}: {response.text}")
        return response.json()["choices"][0]["message"]["content"]

    raise RuntimeError("Still rate-limited after several retries. Wait a minute and try again.")


if __name__ == "__main__":
    print("TEST 1: general knowledge")
    print(ask_llm([
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user", "content": "In two sentences, what is RAG in AI?"},
    ]))

    print("\nTEST 2: a question about YOUR documents, with no documents given")
    print(ask_llm([
        {"role": "system", "content": "You are a university helpdesk assistant."},
        {"role": "user", "content": "What is the attendance requirement at Demo University?"},
    ]))