from datetime import datetime, timedelta
from typing import Dict
import random
import re


def normalize_time_24h(time_str: str) -> str:
    """Normalize '3:30 PM', '9:00 AM', or '14:30' into 24-hour 'HH:MM' format."""
    cleaned = time_str.strip().upper()
    match = re.match(r"^(\d{1,2}):(\d{2})(?:\s*(AM|PM))?$", cleaned)
    if not match:
        return time_str.strip()
    hour = int(match.group(1))
    minute = int(match.group(2))
    meridiem = match.group(3)
    if meridiem == "PM" and hour < 12:
        hour += 12
    elif meridiem == "AM" and hour == 12:
        hour = 0
    return f"{hour:02d}:{minute:02d}"


def book_appointment(schedule: Dict, req: Dict) -> Dict:
    start_time_norm = normalize_time_24h(req["start_time"])
    booking_id = f"APPT-{req['date']}-{random.randint(100,999)}"
    confirmation_code = "".join(
        random.choice("ABCDEFGHJKLMNPQRSTUVWX123456789") for _ in range(6)
    )

    durations = {
        "consultation": 30,
        "followup": 15,
        "physical": 45,
        "specialist": 60,
    }
    start = datetime.strptime(start_time_norm, "%H:%M")
    end = start + timedelta(minutes=durations.get(req["appointment_type"], 30))

    normalized_req = {**req, "start_time": start_time_norm}

    schedule.setdefault("bookings", []).append(
        {
            "booking_id": booking_id,
            "date": normalized_req["date"],
            "start_time": start_time_norm,
            "end_time": end.strftime("%H:%M"),
            "appointment_type": normalized_req["appointment_type"],
            "patient": normalized_req["patient"],
            "reason": normalized_req.get("reason", ""),
        }
    )

    return {
        "booking_id": booking_id,
        "status": "confirmed",
        "confirmation_code": confirmation_code,
        "details": {
            **normalized_req,
            "end_time": end.strftime("%H:%M"),
        },
    }
