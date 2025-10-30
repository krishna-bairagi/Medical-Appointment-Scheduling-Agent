from datetime import datetime, timedelta
from typing import List, Dict, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel
import json
from pathlib import Path

from ..tools.availability_tool import compute_available_slots
from ..tools.booking_tool import book_appointment

router = APIRouter(tags=["Calendly"])

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SCHEDULE_PATH = DATA_DIR / "doctor_schedule.json"

class AvailabilityResponse(BaseModel):
    date: str
    available_slots: List[Dict]

@router.get("/calendly/availability", response_model=AvailabilityResponse)
def get_availability(
    date: str = Query(..., description="YYYY-MM-DD"),
    appointment_type: str = Query("consultation", description="consultation|followup|physical|specialist"),
):
    schedule = json.loads(SCHEDULE_PATH.read_text())
    slots = compute_available_slots(schedule, date, appointment_type)
    return AvailabilityResponse(date=date, available_slots=slots)

class Patient(BaseModel):
    name: str
    email: str
    phone: str

class BookRequest(BaseModel):
    appointment_type: str
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    patient: Patient
    reason: Optional[str] = None

class BookResponse(BaseModel):
    booking_id: str
    status: str
    confirmation_code: str
    details: Dict

@router.post("/calendly/book", response_model=BookResponse)
def create_booking(req: BookRequest):
    schedule = json.loads(SCHEDULE_PATH.read_text())
    result = book_appointment(schedule, req.model_dump())
    # persist updated schedule
    SCHEDULE_PATH.write_text(json.dumps(schedule, indent=2))
    return BookResponse(**result)