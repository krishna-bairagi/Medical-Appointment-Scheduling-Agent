from __future__ import annotations
from typing import Dict, Any, Optional
import re

from ..rag.faq_rag import FAQRAG
from ..tools.availability_tool import compute_available_slots
from ..tools.booking_tool import book_appointment, normalize_time_24h
from ..llm.llm_router import LLMRouter
from ..storage import CLINIC_INFO_PATH, load_schedule, save_schedule

PHASE_UNDERSTAND = "understand"
PHASE_RECOMMEND = "recommend"
PHASE_CONFIRM = "confirm"

APPT_TYPES = {
    "consultation": 30,
    "followup": 15,
    "physical": 45,
    "specialist": 60,
}

FAQ_KEYWORDS = (
    "insurance",
    "parking",
    "hours",
    "documents",
    "policy",
    "covid",
    "late",
    "cancellation",
    "cancel",
    "service",
    "services",
    "location",
    "address",
    "direction",
    "bring",
    "first visit",
    "billing",
    "payment",
    "co-pay",
    "copay",
)


class SchedulingAgent:
    def __init__(self, conversation_id: str, initial_state: Optional[Dict[str, Any]] = None):
        self.conversation_id = conversation_id
        self.state: Dict[str, Any] = {
            "phase": PHASE_UNDERSTAND,
            "appointment_type": None,
            "preferences": {},
            "selected_slot": None,
            "suggested_slots": [],
            "patient": {},
            "reason": None,
            "last_booking": None,
        }
        if isinstance(initial_state, dict):
            for key in self.state:
                if key in initial_state:
                    self.state[key] = initial_state[key]
        self.rag = FAQRAG(CLNIC_INFO_PATH=str(CLINIC_INFO_PATH))
        self.llm = LLMRouter()

    def _detect_faq(self, text: str) -> bool:
        # Never hijack contact-detail submission in confirm phase as an FAQ
        if self.state.get("phase") == PHASE_CONFIRM and "@" in text:
            return False
        lower = text.lower()
        return any(k in lower for k in FAQ_KEYWORDS)

    def _answer_faq(self, text: str) -> str:
        return self.rag.answer(text)

    def handle_message(self, text: str) -> str:
        # FAQ path with context switching
        if self._detect_faq(text):
            faq_answer = self._answer_faq(text)
            phase = self.state.get("phase")
            if phase == PHASE_RECOMMEND:
                bridge = " If you'd like to continue scheduling, what date and time of day (morning or afternoon) work best?"
            elif phase == PHASE_CONFIRM and self.state.get("selected_slot"):
                bridge = (
                    f" If you'd like to continue scheduling your {self.state['selected_slot']} slot, "
                    "please share your full name, phone number, and email address."
                )
            elif phase == PHASE_CONFIRM:
                bridge = " If you'd like to continue scheduling, which of the suggested time slots works best for you?"
            else:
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
        appt_map = {
            "specialist": "specialist",
            "special": "specialist",
            "physical": "physical",
            "follow": "followup",
            "general": "consultation",
            "consult": "consultation",
        }
        lower = text.lower()
        for k, v in appt_map.items():
            if k in lower:
                self.state["appointment_type"] = v
                break
        reason_match = re.search(r"(headache|checkup|annual|pain|exam|follow[- ]?up|cough|fever)", lower)
        if reason_match:
            self.state["reason"] = reason_match.group(1)

        if "morning" in lower:
            self.state["preferences"]["time_of_day"] = "morning"
        if "afternoon" in lower or "evening" in lower:
            self.state["preferences"]["time_of_day"] = "afternoon"

        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if date_match:
            self.state["preferences"]["date"] = date_match.group(1)

        time_match = re.search(r"(\d{1,2}:\d{2}(?:\s*[APap][Mm])?)", text)

        if not self.state["appointment_type"]:
            return (
                "I'd be happy to help you schedule an appointment! What's the main reason for your visit "
                "today? For example, general consultation (30m), follow-up (15m), physical exam (45m), or specialist consultation (60m)."
            )

        # Direct slot booking shortcut (e.g. clicking a slot from the availability explorer)
        if date_match and time_match:
            slot_time = normalize_time_24h(time_match.group(1))
            self.state["selected_slot"] = slot_time
            self.state["suggested_slots"] = []
            self.state["phase"] = PHASE_CONFIRM
            return (
                f"Excellent! I have held the {slot_time} slot on {self.state['preferences']['date']} "
                f"for your {self.state['appointment_type']}. Before I confirm, I'll need a few details: "
                "your full name, best phone number, and email address for confirmation."
            )

        self.state["phase"] = PHASE_RECOMMEND
        return "Great. Do you have a preferred date, and do you prefer morning or afternoon?"

    def _handle_recommend(self, text: str) -> str:
        lower = text.lower()
        if "morning" in lower:
            self.state["preferences"]["time_of_day"] = "morning"
        if "afternoon" in lower or "evening" in lower:
            self.state["preferences"]["time_of_day"] = "afternoon"
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if date_match:
            self.state["preferences"]["date"] = date_match.group(1)

        schedule = load_schedule()
        date = self.state["preferences"].get("date")
        appointment_type = self.state["appointment_type"] or "consultation"
        if not date:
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
            available_dates = ", ".join(sorted(schedule["working_hours"].keys()))
            return (
                f"I couldn't find available slots on {date}. Would you like to try another date "
                f"(available clinic dates: {available_dates}), or I can suggest alternatives like tomorrow morning/afternoon?"
            )
        top = slots[:5]
        pretty = "\n".join([f"- {s['start_time']} to {s['end_time']}" for s in top if s.get("available")])
        self.state["phase"] = PHASE_CONFIRM
        self.state["suggested_slots"] = top
        return f"Here are a few options on {date}:\n{pretty}\nWhich works best for you?"

    def _handle_confirm(self, text: str) -> str:
        # collect patient details when email & phone are provided and a slot is selected
        if "@" in text and re.search(r"\+?\d[\d\-() ]{6,}", text):
            email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
            phone_match = re.search(r"\+?\d[\d\-() ]{6,}", text)
            # extract name cleanly by removing email & phone tokens if needed
            cleaned_for_name = text
            if email_match:
                cleaned_for_name = cleaned_for_name.replace(email_match.group(0), " ")
            if phone_match:
                cleaned_for_name = cleaned_for_name.replace(phone_match.group(0), " ")
            name_match = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)", cleaned_for_name)
            if not name_match:
                words = [w.strip(",.:;") for w in cleaned_for_name.split() if w.strip(",.:;").isalpha()]
                extracted_name = " ".join(words[:3]).title() if words else "Patient"
            else:
                extracted_name = name_match.group(1)

            patient = {
                "name": extracted_name,
                "email": email_match.group(0) if email_match else "",
                "phone": phone_match.group(0).strip() if phone_match else "",
            }
            self.state["patient"] = patient
            schedule = load_schedule()
            req = {
                "appointment_type": self.state.get("appointment_type") or "consultation",
                "date": self.state["preferences"].get("date") or sorted(schedule["working_hours"].keys())[0],
                "start_time": self.state.get("selected_slot") or "10:00",
                "patient": patient,
                "reason": self.state.get("reason") or "",
            }
            result = book_appointment(schedule, req)
            save_schedule(schedule)
            self.state["last_booking"] = result
            self.state["suggested_slots"] = []
            self.state["selected_slot"] = None
            self.state["phase"] = PHASE_UNDERSTAND
            return (
                f"All set! Your appointment is confirmed for {result['details']['date']} at {result['details']['start_time']}. "
                f"You'll receive a confirmation email at {patient['email']}. The confirmation code is {result['confirmation_code']}. "
                "Is there anything else you'd like to know about your visit?"
            )

        # select a slot
        m = re.search(r"(\d{1,2}:\d{2}(?:\s*[APap][Mm])?)", text)
        if m:
            start = normalize_time_24h(m.group(1))
            self.state["selected_slot"] = start
            return (
                "Excellent! Before I confirm, I'll need a few details: your full name, best phone number, and email address for confirmation."
            )

        return "I can confirm a time once you choose one of the suggested slots, or share your contact details to proceed."
