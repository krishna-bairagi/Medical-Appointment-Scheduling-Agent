import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

class NullLLM:
    def rewrite(self, system_prompt: str, user_text: str, draft_reply: str) -> str:
        return draft_reply

class LLMRouter:
    def __init__(self):
        provider = os.getenv("LLM_PROVIDER", "none").lower()
        self.system_prompt = (
            os.getenv(
                "SYSTEM_PROMPT",
                "You are a helpful, empathetic medical scheduling assistant.",
            )
        )
        self.client = None
        if provider == "gemini":
            from .gemini_client import GeminiClient

            api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            model = os.getenv("LLM_MODEL", "gemini-1.5-flash")
            if api_key:
                try:
                    self.client = GeminiClient(api_key=api_key, model=model)
                except Exception:
                    self.client = None
        if self.client is None:
            self.client = NullLLM()

    def rewrite(self, user_text: str, draft_reply: str) -> str:
        return self.client.rewrite(self.system_prompt, user_text, draft_reply)