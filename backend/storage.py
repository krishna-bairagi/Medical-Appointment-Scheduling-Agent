"""Storage helpers that work seamlessly on local filesystems and read-only Vercel serverless."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SEED_SCHEDULE_PATH = DATA_DIR / "doctor_schedule.json"
CLINIC_INFO_PATH = DATA_DIR / "clinic_info.json"
TMP_SCHEDULE_PATH = Path("/tmp/medical_agent_doctor_schedule.json")


def get_schedule_path() -> Path:
    """Return writable schedule JSON path, copying seed data to /tmp on Vercel."""
    override = os.environ.get("MEDICAL_AGENT_SCHEDULE_PATH")
    if override:
        target = Path(override)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SEED_SCHEDULE_PATH, target)
        return target

    if os.environ.get("VERCEL"):
        if not TMP_SCHEDULE_PATH.exists():
            shutil.copyfile(SEED_SCHEDULE_PATH, TMP_SCHEDULE_PATH)
        return TMP_SCHEDULE_PATH

    return SEED_SCHEDULE_PATH


def load_schedule() -> Dict[str, Any]:
    path = get_schedule_path()
    return json.loads(path.read_text(encoding="utf-8"))


def save_schedule(schedule: Dict[str, Any]) -> Path:
    path = get_schedule_path()
    payload = json.dumps(schedule, indent=2)
    try:
        path.write_text(payload, encoding="utf-8")
        return path
    except OSError:
        # Fallback if the deployment filesystem is read-only
        TMP_SCHEDULE_PATH.write_text(payload, encoding="utf-8")
        return TMP_SCHEDULE_PATH


def load_clinic_info() -> Dict[str, Any]:
    return json.loads(CLINIC_INFO_PATH.read_text(encoding="utf-8"))
