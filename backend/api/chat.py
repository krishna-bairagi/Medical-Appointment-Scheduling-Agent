from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Dict, Any

from ..agent.scheduling_agent import SchedulingAgent
from ..storage import load_clinic_info, load_schedule

router = APIRouter(tags=["Chat"])

# In-memory conversations (hydrated from client state when serverless cold-starts)
_conversations: Dict[str, SchedulingAgent] = {}


class ChatRequest(BaseModel):
    conversation_id: str
    message: str
    state: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    reply: str
    state: Dict[str, Any]


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    conv = _conversations.get(req.conversation_id)
    if not conv:
        conv = SchedulingAgent(
            conversation_id=req.conversation_id,
            initial_state=req.state,
        )
        _conversations[req.conversation_id] = conv
    elif req.state is not None:
        # Keep serverless multi-instance calls synchronized with client state
        for key in conv.state:
            if key in req.state:
                conv.state[key] = req.state[key]

    reply = conv.handle_message(req.message)
    return ChatResponse(reply=reply, state=conv.state)


@router.get("/clinic-info")
def get_clinic_info():
    return load_clinic_info()


@router.get("/schedule/dates")
def get_schedule_dates():
    schedule = load_schedule()
    return {
        "dates": sorted(schedule.get("working_hours", {}).keys()),
        "working_hours": schedule.get("working_hours", {}),
        "booking_count": len(schedule.get("bookings", [])),
    }
