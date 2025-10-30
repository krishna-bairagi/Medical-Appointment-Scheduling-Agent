import os
from typing import Optional

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover
    genai = None


class GeminiClient:
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        if genai is None:
            raise RuntimeError("google-generativeai not installed")
        genai.configure(api_key=api_key)
        self.model_name = model
        self.model = genai.GenerativeModel(model)

    def rewrite(self, system_prompt: str, user_text: str, draft_reply: str) -> str:
        prompt = (
            f"{system_prompt}\n\n"
            f"User: {user_text}\n"
            f"Assistant draft: {draft_reply}\n\n"
            "Rewrite the assistant draft into a natural, empathetic, concise response for a healthcare context. "
            "Preserve all factual content and any explicit times, names, and codes."
        )
        try:
            resp = self.model.generate_content(prompt)
            text = getattr(resp, "text", None)
            return text or draft_reply
        except Exception:
            return draft_reply