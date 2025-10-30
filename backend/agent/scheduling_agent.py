from __future__ import annotations
from typing import Dict, Any, List
import re
import json
from pathlib import Path

from ..rag.faq_rag import FAQRAG
from ..tools.availability_tool import compute_available_slots
from ..tools.booking_tool import book_appointment
from ..llm.llm_router import LLMRouter

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SCHEDULE_PATH = DATA_DIR / "doctor_schedule.json"
CLINIC_INFO_PATH = DATA_DIR / "clinic_info.json"

PHASE_UNDERSTAND = "understand"
PHASE_RECOMMEND = "recommend"
PHASE_CONFIRM = "confirm"

APPT_TYPES = {
    "consultation": 30,
    "followup": 15,
    "physical": 45,
    "specialist": 60,
}

class SchedulingAgent:
    def __init__(self, conversation_id: str):
        self.conversation_id = conversation_id
        self.state: Dict[str, Any] = {
            "phase": PHASE_UNDERSTAND,
            "appointment_type": None,
            "preferences": {},
            "selected_slot": None,
            "patient": {},
            "reason": None,
        }
        self.rag = FAQRAG(CLNIC_INFO_PATH=str(CLINIC_INFO_PATH))
        self.llm = LLMRouter()

    def _detect_faq(self, text: str) -> bool:
        keywords = ["insurance", "parking", "hours", "documents", "policy", "covid", "late", "cancellation"]
        return any(k in text.lower() for k in keywords)

    def _answer_faq(self, text: str) -> str:
        answer = self.rag.answer(text)
        return answer

    def handle_message(self, text: str) -> str:
        # FAQ path with context switching
        if self._detect_faq(text):
            faq_answer = self._answer_faq(text)
            # bridge back to scheduling
            bridge = " If you'd like to continue scheduling, what brings you in today?"
            # Do not rewrite FAQ answers to avoid altering key facts
            return faq_answer + bridge

        phase = self.state.get("phase")
        if phase == PHASE_UNDERSTAND:
            reply = self._handle_understand(text)
        elif phase == PHASE_RECOMMEND:
            reply = self._handle_recommend(text)
        elif phase == PHASE_CONFIRM:
            reply = self._handle_confirm(text)
        else:
            self.state["phase"] = PHASE_UNDERSTAND
            reply = self._handle_understand(text)
        # Rewrite with LLM for empathy if configured (non-FAQ only)
        return self.llm.rewrite(user_text=text, draft_reply=reply)

    def _handle_understand(self, text: str) -> str:
        # Determine appointment type
        appt_map = {
            "general": "consultation",
            "consult": "consultation",
            "follow": "followup",
            "physical": "physical",
            "special": "specialist",
        }
        lower = text.lower()
        for k, v in appt_map.items():
            if k in lower:
                self.state["appointment_type"] = v
                break
        reason_match = re.search(r"(headache|checkup|annual|pain|exam|follow[- ]?up)", lower)
        if reason_match:
            self.state["reason"] = reason_match.group(1)
        # Preference extraction
        if "morning" in lower:
            self.state["preferences"]["time_of_day"] = "morning"
        if "afternoon" in lower or "evening" in lower:
            self.state["preferences"]["time_of_day"] = "afternoon"
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if date_match:
            self.state["preferences"]["date"] = date_match.group(1)

        if not self.state["appointment_type"]:
            return (
                "I'd be happy to help you schedule an appointment! What's the main reason for your visit "
                "today? For example, general consultation (30m), follow-up (15m), physical exam (45m), or specialist consultation (60m)."
            )
        self.state["phase"] = PHASE_RECOMMEND
        return "Great. Do you have a preferred date, and do you prefer morning or afternoon?"

    def _handle_recommend(self, text: str) -> str:
        # update preferences
        lower = text.lower()
        if "morning" in lower:
            self.state["preferences"]["time_of_day"] = "morning"
        if "afternoon" in lower or "evening" in lower:
            self.state["preferences"]["time_of_day"] = "afternoon"
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if date_match:
            self.state["preferences"]["date"] = date_match.group(1)

        schedule = json.loads(SCHEDULE_PATH.read_text())
        date = self.state["preferences"].get("date")
        appointment_type = self.state["appointment_type"] or "consultation"
        if not date:
            # suggest next three dates from schedule
            upcoming_dates = sorted(schedule["working_hours"].keys())[:3]
            date = upcoming_dates[0]
            self.state["preferences"]["date"] = date
        slots = compute_available_slots(
            schedule,
            date,
            appointment_type,
            tod_pref=self.state["preferences"].get("time_of_day"),
        )
        if not slots:
            return (
                f"I couldn't find available slots on {date}. Would you like to try another date, or I can suggest alternatives like tomorrow morning/afternoon?"
            )
        # present top 3–5 slots
        top = slots[:5]
        pretty = "\n".join([f"- {s['start_time']} to {s['end_time']}" for s in top if s.get("available")])
        self.state["phase"] = PHASE_CONFIRM
        self.state["suggested_slots"] = top
        return f"Here are a few options on {date}:\n{pretty}\nWhich works best for you?"

    def _handle_confirm(self, text: str) -> str:
        # select a slot
        m = re.search(r"(\d{1,2}:\d{2})", text)
        if m:
            start = m.group(1)
            self.state["selected_slot"] = start
            return (
                "Excellent! Before I confirm, I'll need a few details: your full name, best phone number, and email address for confirmation."
            )
        # collect patient details
        if "@" in text and re.search(r"\+?\d[\d\- ]{6,}", text):
            # naive extraction
            email_match = re.search(r"[\w\.-]+@[\w\.-]+", text)
            phone_match = re.search(r"\+?\d[\d\- ]{6,}", text)
            name_match = re.search(r"([A-Z][a-z]+\s+[A-Z][a-z]+)", text)
            patient = {
                "name": name_match.group(1) if name_match else "Patient",
                "email": email_match.group(0) if email_match else "",
                "phone": phone_match.group(0) if phone_match else "",
            }
            self.state["patient"] = patient
            # perform booking
            schedule = json.loads(SCHEDULE_PATH.read_text())
            req = {
                "appointment_type": self.state["appointment_type"],
                "date": self.state["preferences"]["date"],
                "start_time": self.state["selected_slot"],
                "patient": patient,
                "reason": self.state.get("reason") or "",
            }
            result = book_appointment(schedule, req)
            SCHEDULE_PATH.write_text(json.dumps(schedule, indent=2))
            self.state["phase"] = PHASE_UNDERSTAND
            return (
                f"All set! Your appointment is confirmed for {req['date']} at {req['start_time']}. "
                f"You'll receive a confirmation email at {patient['email']}. The confirmation code is {result['confirmation_code']}. "
                "Is there anything else you'd like to know about your visit?"
            )
        return "I can confirm a time once you choose one of the suggested slots, or share your contact details to proceed."