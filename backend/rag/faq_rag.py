from typing import List
from pathlib import Path
import json

from .vector_store import LocalTFIDFStore

class FAQRAG:
    def __init__(self, CLNIC_INFO_PATH: str):
        self.path = Path(CLNIC_INFO_PATH)
        self.data = json.loads(self.path.read_text())
        # flatten into texts with metadata
        docs = []
        for section, items in self.data.items():
            if isinstance(items, dict):
                for k, v in items.items():
                    docs.append({"text": f"{k}: {v}", "meta": {"section": section, "key": k}})
            elif isinstance(items, list):
                for v in items:
                    docs.append({"text": f"{section}: {v}", "meta": {"section": section}})
            else:
                docs.append({"text": f"{section}: {items}", "meta": {"section": section}})
        self.store = LocalTFIDFStore(docs)

    def answer(self, query: str) -> str:
        q = query.lower()
        # lightweight intent routing for deterministic answers
        if "insurance" in q or "accept" in q:
            providers = self.data.get("Insurance & Billing", {}).get("Accepted Providers")
            if providers:
                return f"We accept: {providers}."
        if "parking" in q:
            info = self.data.get("Clinic Details", {}).get("Parking")
            if info:
                return info
        if "hours" in q or "open" in q:
            hours = self.data.get("Clinic Details", {}).get("Hours")
            if hours:
                return f"Our hours: {hours}."
        # fallback to similarity search
        results = self.store.search(query, top_k=3)
        if not results:
            return "I'm not certain. Please contact our office for details."
        # compose brief answer
        snippets = [r["text"] for r in results]
        return "Here’s what I found: " + "; ".join(snippets)