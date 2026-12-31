import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from httpx import HTTPError
from langchain_core.exceptions import LangChainException

from .agent import create_itinerary
from .models import PlanResponse, ProfileResponse, TravelerProfile, TripRequest
from .profile_store import (
    ProfileStoreError,
    load_profile,
    save_profile,
    storage_configured,
)

app = FastAPI(title="Local Travel Planner", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "PUT", "POST"],
    allow_headers=["Content-Type"],
)

VISA_GUIDANCE = [
    "Visa and entry rules depend on citizenship, passport, destination, and travel dates; this app does not determine eligibility.",
    "Check the destination government's official immigration or visa website and its embassy or consulate for your citizenship.",
    "Verify passport validity, transit visa rules, permitted stay, entry forms, vaccination requirements, and processing times directly with official sources.",
]


@app.get("/api/health")
def health():
    provider = os.getenv("TRAVEL_AGENT_MODEL_PROVIDER", "ollama").strip().lower()
    model = os.getenv(
        "TRAVEL_AGENT_MODEL", os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
    )
    return {
        "status": "ok",
        "model_provider": provider,
        "model": model,
        "encrypted_profile_storage_configured": storage_configured(),
    }


@app.get("/api/profile", response_model=ProfileResponse)
def get_profile():
    try:
        profile = load_profile() if storage_configured() else None
    except ProfileStoreError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return ProfileResponse(
        profile=profile,
        encrypted_storage_configured=storage_configured(),
    )


@app.put("/api/profile", response_model=ProfileResponse)
def put_profile(profile: TravelerProfile):
    try:
        save_profile(profile)
    except ProfileStoreError as exc:
        status_code = 503 if not storage_configured() else 500
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return ProfileResponse(profile=profile, encrypted_storage_configured=True)


@app.post("/api/plan", response_model=PlanResponse)
async def plan_trip(trip: TripRequest):
    try:
        profile = load_profile() if storage_configured() else None
        itinerary = await create_itinerary(trip, profile)
    except ProfileStoreError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except (ConnectionError, TimeoutError, OSError, HTTPError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not reach the configured local model: {exc}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LangChainException as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "The itinerary model request failed. Check that the selected "
                f"local model server is running. Details: {exc}"
            ),
        ) from exc
    return PlanResponse(itinerary=itinerary, visa_guidance=VISA_GUIDANCE)
