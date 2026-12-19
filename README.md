# Medical Appointment Scheduling Agent

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-0ea5e9?style=for-the-badge&logo=vercel&logoColor=white)](https://medical-appointment-scheduling-agen.vercel.app)

**Live Demo:** [https://medical-appointment-scheduling-agen.vercel.app](https://medical-appointment-scheduling-agen.vercel.app)

This project implements an intelligent conversational agent that schedules medical appointments via a Calendly-like API, recommends time slots intelligently, and answers clinic FAQs using a lightweight pure-Python TF-IDF RAG system. It includes a FastAPI backend, a responsive React + Vite frontend, and one-command Vercel serverless deployment.

## Features
- **Live Conversational Scheduling:** Multi-turn booking across three phases — visit needs → date & slot recommendation → patient details & confirmation
- **Context Switching with Clinic FAQ RAG:** Ask about insurance, clinic hours, parking, services, policies, or visit prep mid-booking without losing conversation state
- **Smart Slot Recommendations:** Filters working hours and existing bookings by appointment duration (`consultation` 30m, `followup` 15m, `physical` 45m, `specialist` 60m) and time-of-day preference (morning/afternoon)
- **Live Availability Explorer:** Interactive date, visit type, and time-of-day availability sidebar backed by `/api/calendly/availability`
- **Serverless-Ready Architecture:** Pure-Python TF-IDF cosine similarity retrieval (zero heavy ML binary dependencies), stateless client-hydrated conversation continuity, and `/tmp` runtime persistence on Vercel
- **Zero-Key Deterministic Mode:** Works 100% live out of the box without `GEMINI_API_KEY`, with optional Gemini empathetic response rewriting when configured

## Tech Stack
- **Backend:** FastAPI (Python 3.12+), Pydantic v2
- **RAG Vector Store:** Pure-Python TF-IDF + cosine similarity (`backend/rag/vector_store.py`) over `data/clinic_info.json`
- **LLM Layer:** Pluggable `LLMRouter` with deterministic fallback and optional Gemini rewrite
- **Frontend:** React 18 + Vite 5 SPA served alongside FastAPI via `api/index.py`
- **Deployment:** Vercel Serverless (`vercel.json` + `api/index.py`)

## Setup & Local Development
1. Install Python dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
2. Install frontend dependencies and build:
   ```bash
   cd frontend && npm ci && npm run build
   ```
3. Run the backend (or run both with Vite dev proxy):
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   # In another terminal (optional hot reload):
   cd frontend && npm run dev
   ```
4. Optional Gemini empathetic rewrite:
   - Set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-1.5-flash`, and `GEMINI_API_KEY` in `.env`.
   - Leave unset to run in deterministic mode (default).

## API Endpoints
- `GET /api/health` (and `/health`) — service health & active LLM mode
- `POST /api/chat` — conversational scheduling + RAG FAQ agent
- `GET /api/clinic-info` — structured clinic knowledge base
- `GET /api/schedule/dates` — available clinic dates and working hours
- `GET /api/calendly/availability` — open slots filtered by `date`, `appointment_type`, and optional `time_of_day`
- `POST /api/calendly/book` — direct booking endpoint returning booking ID and confirmation code

## Testing
```bash
pytest -v
```
Unit and integration tests in `tests/test_agent.py` and `tests/test_api_and_vercel.py` cover conversational booking flows, mid-flow FAQ context switching, pure-Python TF-IDF ranking, time-of-day slot filtering, Vercel `/tmp` storage fallback, stateless multi-turn hydration, and `api/index.py` SPA + health routing.

## Project Structure
```
Medical-Appointment-Scheduling-Agent/
├── api/
│   └── index.py                  # Vercel FastAPI + StaticFiles SPA entrypoint
├── vercel.json                   # Vercel build & function bundling config
├── requirements.txt              # Lean serverless Python dependencies
├── backend/
│   ├── main.py
│   ├── storage.py                # Local + Vercel /tmp schedule persistence
│   ├── agent/
│   │   ├── scheduling_agent.py
│   │   └── prompts.py
│   ├── rag/
│   │   ├── faq_rag.py
│   │   ├── embeddings.py
│   │   └── vector_store.py       # Pure-Python TF-IDF cosine similarity store
│   ├── api/
│   │   ├── chat.py
│   │   └── calendly_integration.py
│   ├── tools/
│   │   ├── availability_tool.py
│   │   └── booking_tool.py
│   ├── llm/
│   │   ├── llm_router.py
│   │   └── gemini_client.py
│   └── models/
│       └── schemas.py
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── styles.css
│       └── components/
│           ├── ChatInterface.jsx
│           └── AppointmentConfirmation.jsx
├── data/
│   ├── clinic_info.json
│   └── doctor_schedule.json
└── tests/
    ├── conftest.py
    ├── test_agent.py
    └── test_api_and_vercel.py
```
