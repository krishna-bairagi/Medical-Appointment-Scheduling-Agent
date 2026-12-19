import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Medical Appointment Scheduling Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
from .api.chat import router as chat_router  # noqa: E402
from .api.calendly_integration import router as calendly_router  # noqa: E402

app.include_router(chat_router, prefix="/api")
app.include_router(calendly_router, prefix="/api")


def _health_payload():
    has_gemini = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    provider = os.getenv("LLM_PROVIDER", "none").lower()
    mode = "gemini" if (provider == "gemini" and has_gemini) else "deterministic"
    return {
        "status": "ok",
        "service": "medical-appointment-scheduling-agent",
        "llm_mode": mode,
    }


@app.get("/health")
def health():
    return _health_payload()


@app.get("/api/health")
def api_health():
    return _health_payload()
