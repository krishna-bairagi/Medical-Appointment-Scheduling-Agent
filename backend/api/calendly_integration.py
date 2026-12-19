from typing import List, Dict, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..tools.availability_tool import compute_available_slots
from ..tools.booking_tool import book_appointment
from ..storage import load_schedule, save_schedule

router = APIRouter(tags=["Calendly"])


class AvailabilityResponse(BaseModel):
    date: str
    available_slots: List[Dict]


@router.get("/calendly/availability", response_model=AvailabilityResponse)
def get_availability(
    date: str = Query(..., description="YYYY-MM-DD"),
    appointment_type: str = Query(
        "consultation",
        description="consultation|followup|physical|specialist",
    ),
    time_of_day: Optional[str] = Query(None, description="morning|afternoon"),
):
    schedule = load_schedule()
    slots = compute_available_slots(
        schedule,
        date,
        appointment_type,
        tod_pref=time_of_day,
    )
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
    schedule = load_schedule()
    result = book_appointment(schedule, req.model_dump())
    save_schedule(schedule)
    return BookResponse(**result)
