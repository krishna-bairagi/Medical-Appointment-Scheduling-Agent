from pathlib import Path
import json

from .vector_store import LocalTFIDFStore


class FAQRAG:
    def __init__(self, CLNIC_INFO_PATH: str):
        self.path = Path(CLNIC_INFO_PATH)
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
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
        if "service" in q or "offer" in q:
            appt_types = self.data.get("Services", {}).get("Appointment Types")
            preventive = self.data.get("Services", {}).get("Preventive Care")
            if appt_types:
                extra = f" We also offer {preventive.lower()}." if preventive else ""
                return f"We offer: {appt_types}.{extra}"
        if "location" in q or "address" in q or "where" in q or "direction" in q:
            loc = self.data.get("Clinic Details", {}).get("Location")
            directions = self.data.get("Clinic Details", {}).get("Directions")
            if loc:
                return f"We are located at {loc}. {directions or ''}".strip()
        if "cancel" in q:
            policy = self.data.get("Policies", {}).get("Cancellation")
            if policy:
                return f"Cancellation policy: {policy}."
        if "late" in q:
            policy = self.data.get("Policies", {}).get("Late Arrival")
            if policy:
                return f"Late arrival policy: {policy}."
        if "covid" in q or "mask" in q:
            policy = self.data.get("Policies", {}).get("COVID-19")
            if policy:
                return f"COVID-19 policy: {policy}."
        if "document" in q or "bring" in q or "first visit" in q:
            docs_req = self.data.get("Visit Preparation", {}).get("Required Documents")
            first = self.data.get("Visit Preparation", {}).get("First Visit")
            if docs_req:
                return f"Please bring: {docs_req}. {first or ''}".strip()
        # fallback to similarity search
        results = self.store.search(query, top_k=3)
        if not results:
            return "I'm not certain. Please contact our office for details."
        snippets = [r["text"] for r in results]
        return "Here’s what I found: " + "; ".join(snippets)
