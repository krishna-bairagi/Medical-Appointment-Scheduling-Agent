import importlib
from fastapi.testclient import TestClient

from backend.main import app as backend_app
from backend.rag.faq_rag import FAQRAG
from backend.rag.vector_store import LocalTFIDFStore
from backend.storage import CLINIC_INFO_PATH, get_schedule_path, load_schedule, save_schedule
from backend.tools.availability_tool import compute_available_slots
from backend.api import chat as chat_module


def test_pure_python_tfidf_store_ranking():
    docs = [
        {"text": "Parking: Garage parking available on 2nd Ave; validate at front desk."},
        {"text": "Accepted Providers: Blue Cross Blue Shield, Aetna, Cigna, Medicare"},
        {"text": "Cancellation: Please cancel at least 24 hours in advance"},
    ]
    store = LocalTFIDFStore(docs)
    top_parking = store.search("Where can I park near 2nd Ave?", top_k=1)
    assert "Parking" in top_parking[0]["text"]
    top_cancel = store.search("What is your cancellation policy?", top_k=1)
    assert "Cancellation" in top_cancel[0]["text"]


def test_faq_rag_answers_services_and_location():
    rag = FAQRAG(CLNIC_INFO_PATH=str(CLINIC_INFO_PATH))
    services_ans = rag.answer("What services do you offer?")
    assert "consultation" in services_ans.lower()
    loc_ans = rag.answer("Where is the clinic located?")
    assert "123 health st" in loc_ans.lower()


def test_availability_time_of_day_filter():
    schedule = load_schedule()
    morning = compute_available_slots(schedule, "2024-01-17", "consultation", tod_pref="morning")
    afternoon = compute_available_slots(schedule, "2024-01-17", "consultation", tod_pref="afternoon")
    assert morning and all(int(s["start_time"].split(":")[0]) < 12 for s in morning)
    assert afternoon and all(int(s["start_time"].split(":")[0]) >= 12 for s in afternoon)


def test_vercel_storage_uses_tmp(monkeypatch):
    monkeypatch.delenv("MEDICAL_AGENT_SCHEDULE_PATH", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    path = get_schedule_path()
    assert str(path).startswith("/tmp/")
    schedule = load_schedule()
    assert "working_hours" in schedule
    saved = save_schedule(schedule)
    assert str(saved).startswith("/tmp/")


def test_api_endpoints_and_stateless_multiturn_booking():
    client = TestClient(backend_app)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["llm_mode"] == "deterministic"

    info = client.get("/api/clinic-info")
    assert info.status_code == 200
    assert "Clinic Details" in info.json()

    dates = client.get("/api/schedule/dates")
    assert dates.status_code == 200
    assert "2024-01-17" in dates.json()["dates"]

    avail = client.get("/api/calendly/availability?date=2024-01-17&appointment_type=consultation&time_of_day=afternoon")
    assert avail.status_code == 200
    slots = avail.json()["available_slots"]
    assert len(slots) > 0
    assert all(int(s["start_time"].split(":")[0]) >= 12 for s in slots)

    # Multi-turn booking with simulated serverless cold-start (clearing _conversations between calls)
    conv_id = "stateless-test-1"
    r1 = client.post("/api/chat", json={"conversation_id": conv_id, "message": "I need a general consultation afternoon"})
    assert r1.status_code == 200
    state1 = r1.json()["state"]
    assert state1["phase"] == "recommend"

    chat_module._conversations.clear()
    r2 = client.post("/api/chat", json={"conversation_id": conv_id, "message": "2024-01-17 afternoon", "state": state1})
    assert r2.status_code == 200
    state2 = r2.json()["state"]
    assert state2["phase"] == "confirm"
    assert len(state2["suggested_slots"]) > 0

    # Ask an FAQ mid-flow without losing booking state
    chat_module._conversations.clear()
    r_faq = client.post("/api/chat", json={"conversation_id": conv_id, "message": "What insurance do you accept?", "state": state2})
    assert r_faq.status_code == 200
    assert "blue cross blue shield" in r_faq.json()["reply"].lower()
    state_after_faq = r_faq.json()["state"]
    assert state_after_faq["phase"] == "confirm"

    chat_module._conversations.clear()
    chosen_slot = state2["suggested_slots"][0]["start_time"]
    r3 = client.post("/api/chat", json={"conversation_id": conv_id, "message": chosen_slot, "state": state_after_faq})
    assert r3.status_code == 200
    state3 = r3.json()["state"]
    assert state3["selected_slot"] == chosen_slot

    chat_module._conversations.clear()
    r4 = client.post(
        "/api/chat",
        json={
            "conversation_id": conv_id,
            "message": "Alice Rivera alice@example.com +1-555-0199",
            "state": state3,
        },
    )
    assert r4.status_code == 200
    body4 = r4.json()
    assert "confirmed" in body4["reply"].lower()
    assert body4["state"]["last_booking"]["status"] == "confirmed"
    assert body4["state"]["last_booking"]["details"]["start_time"] == chosen_slot


def test_vercel_entrypoint_serves_spa_and_health():
    api_index = importlib.import_module("api.index")
    client = TestClient(api_index.app)

    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "text/html" in root_res.headers.get("content-type", "")
    assert "data:image/svg+xml" in root_res.text

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"
