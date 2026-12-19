from datetime import datetime, timedelta
from typing import List, Dict, Optional

APPT_TYPES = {
    "consultation": 30,
    "followup": 15,
    "physical": 45,
    "specialist": 60,
}


def parse_time(s: str) -> datetime:
    return datetime.strptime(s, "%H:%M")


def fmt_time(dt: datetime) -> str:
    return dt.strftime("%H:%M")


def compute_available_slots(
    schedule: Dict,
    date: str,
    appointment_type: str,
    tod_pref: Optional[str] = None,
) -> List[Dict]:
    working = schedule["working_hours"].get(date)
    if not working:
        return []
    start = parse_time(working["start"])
    end = parse_time(working["end"])
    duration_min = APPT_TYPES.get(appointment_type, 30)
    step = timedelta(minutes=15)  # slot granularity
    existing = [
        (parse_time(b["start_time"]), parse_time(b["end_time"]))
        for b in schedule.get("bookings", [])
        if b.get("date") == date
    ]

    slots = []
    cur = start
    while cur + timedelta(minutes=duration_min) <= end:
        s = cur
        e = cur + timedelta(minutes=duration_min)
        if tod_pref == "morning" and s.hour >= 12:
            cur += step
            continue
        if tod_pref == "afternoon" and s.hour < 12:
            cur += step
            continue
        available = all(not (s < be and e > bs) for (bs, be) in existing)
        if available:
            slots.append(
                {
                    "start_time": fmt_time(s),
                    "end_time": fmt_time(e),
                    "available": True,
                }
            )
        cur += step
    return slots
