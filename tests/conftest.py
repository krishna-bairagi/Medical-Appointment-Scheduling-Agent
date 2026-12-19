import shutil
import pytest
from backend.storage import SEED_SCHEDULE_PATH


@pytest.fixture(autouse=True)
def isolated_schedule(tmp_path, monkeypatch):
    """Copy seed schedule into a per-test temp file so git-tracked data stays clean."""
    schedule_copy = tmp_path / "doctor_schedule.json"
    shutil.copyfile(SEED_SCHEDULE_PATH, schedule_copy)
    monkeypatch.setenv("MEDICAL_AGENT_SCHEDULE_PATH", str(schedule_copy))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "none")
    return schedule_copy
