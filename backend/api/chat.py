from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Dict, Any

from ..agent.scheduling_agent import SchedulingAgent

router = APIRouter(tags=["Chat"])

# simple in-memory conversations
_conversations: Dict[str, SchedulingAgent] = {}

class ChatRequest(BaseModel):
    conversation_id: str
    message: str

class ChatResponse(BaseModel):
    reply: str
    state: Dict[str, Any]

@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    conv = _conversations.get(req.conversation_id)
    if not conv:
        conv = SchedulingAgent(conversation_id=req.conversation_id)
        _conversations[req.conversation_id] = conv
    reply = conv.handle_message(req.message)
    return ChatResponse(reply=reply, state=conv.state)