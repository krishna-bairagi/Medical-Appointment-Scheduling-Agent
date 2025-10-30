from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from pathlib import Path

def main():
    p = Path(__file__).resolve().parents[1] / "architecture_diagram.pdf"
    c = canvas.Canvas(str(p), pagesize=letter)
    w, h = letter
    y = h - 40
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Medical Appointment Scheduling Agent - Architecture Diagram")
    c.setFont("Helvetica", 11)
    y -= 30
    c.drawString(40, y, "Conversation Agent Flow")
    y -= 20
    c.drawString(60, y, "User -> Chat API -> SchedulingAgent -> Tools -> Calendly API (mock)")
    y -= 30
    c.drawString(40, y, "Calendly Integration")
    y -= 20
    c.drawString(60, y, "Availability (GET) | Booking (POST) -> doctor_schedule.json")
    y -= 30
    c.drawString(40, y, "RAG Pipeline")
    y -= 20
    c.drawString(60, y, "FAQRAG -> LocalTFIDFStore -> clinic_info.json")
    y -= 30
    c.drawString(40, y, "Tool Calling")
    y -= 20
    c.drawString(60, y, "availability_tool.compute_available_slots, booking_tool.book_appointment")
    y -= 30
    c.drawString(40, y, "Context Switching")
    y -= 20
    c.drawString(60, y, "Detect FAQs mid-booking -> answer -> resume scheduling")
    y -= 30
    c.drawString(40, y, "Error Handling")
    y -= 20
    c.drawString(60, y, "No slots, API failures, invalid input -> graceful responses")
    c.showPage()
    c.save()
    print("Wrote:", p)

if __name__ == "__main__":
    main()