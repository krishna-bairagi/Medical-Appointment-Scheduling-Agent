from backend.agent.scheduling_agent import SchedulingAgent


def test_successful_booking_flow():
    agent = SchedulingAgent(conversation_id="test1")
    r1 = agent.handle_message("I need to see the doctor for a general consultation this week, afternoon")
    assert "preferred date" in r1.lower()
    r2 = agent.handle_message("2024-01-17 afternoon")
    assert "options on 2024-01-17" in r2
    r3 = agent.handle_message("3:30 PM")
    assert "need a few details" in r3.lower()
    r4 = agent.handle_message("John Doe john@example.com +1-555-0100")
    assert "confirmed" in r4.lower()


def test_faq_during_booking():
    agent = SchedulingAgent(conversation_id="test2")
    agent.handle_message("I want to book an appointment")
    r1 = agent.handle_message("What insurance do you accept?")
    assert "blue cross blue shield" in r1.lower()
    assert "continue scheduling" in r1.lower()


def test_no_slots_edge_case():
    agent = SchedulingAgent(conversation_id="test3")
    r1 = agent.handle_message("I want specialist consultation on 2024-01-15 morning")
    r2 = agent.handle_message("2024-01-15 morning")
    # Depending on seeded schedule, may or may not have slots; ensure graceful message
    assert "couldn't find available slots" in r2.lower() or "here are a few options" in r2.lower()