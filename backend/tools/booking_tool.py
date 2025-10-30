from datetime import datetime, timedelta
from typing import Dict
import random


def book_appointment(schedule: Dict, req: Dict) -> Dict:
    # append booking
    booking_id = f"APPT-{req['date']}-{random.randint(100,999)}"
    confirmation_code = "".join(random.choice("ABCDEFGHJKLMNPQRSTUVWX123456789") for _ in range(6))

    # compute end time from start and duration
    durations = {
        "consultation": 30,
        "followup": 15,
        "physical": 45,
        "specialist": 60,
    }
    start = datetime.strptime(req["start_time"], "%H:%M")
    end = start + timedelta(minutes=durations.get(req["appointment_type"], 30))

    schedule.setdefault("bookings", []).append({
        "booking_id": booking_id,
        "date": req["date"],
        "start_time": req["start_time"],
        "end_time": end.strftime("%H:%M"),
        "appointment_type": req["appointment_type"],
        "patient": req["patient"],
        "reason": req.get("reason", ""),
    })

    return {
        "booking_id": booking_id,
        "status": "confirmed",
        "confirmation_code": confirmation_code,
        "details": req,
    }