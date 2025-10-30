from pydantic import BaseModel
from typing import List, Dict, Optional

class Slot(BaseModel):
    start_time: str
    end_time: str
    available: bool

class AvailabilityResponse(BaseModel):
    date: str
    available_slots: List[Slot]

class Patient(BaseModel):
    name: str
    email: str
    phone: str

class BookRequest(BaseModel):
    appointment_type: str
    date: str
    start_time: str
    patient: Patient
    reason: Optional[str] = None

class BookResponse(BaseModel):
    booking_id: str
    status: str
    confirmation_code: str
    details: Dict