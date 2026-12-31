import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from .models import TravelerProfile, TripRequest

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class PlannerState(TypedDict):
    request: str
    traveler_context: str
    itinerary: str


def _chat_model():
    provider = os.getenv("TRAVEL_AGENT_MODEL_PROVIDER", "ollama").strip().lower()
    model_name = os.getenv("TRAVEL_AGENT_MODEL", os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b"))

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=model_name,
            temperature=0.2,
        )
    if provider in {"openai", "vllm"}:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            base_url=os.getenv("TRAVEL_AGENT_BASE_URL", "http://localhost:8000/v1"),
            api_key=os.getenv("TRAVEL_AGENT_API_KEY", "local"),
            model=model_name,
            temperature=0.2,
        )
    raise ValueError(
        "TRAVEL_AGENT_MODEL_PROVIDER must be 'ollama' or 'vllm'."
    )


def _trip_prompt(trip: TripRequest) -> str:
    return (
        f"Origin: {trip.origin}\n"
        f"Destination: {trip.destination}\n"
        f"Dates: {trip.start_date.isoformat()} through {trip.end_date.isoformat()}\n"
        f"Travelers: {trip.travelers}\n"
        f"Budget: {trip.budget or 'not specified'}\n"
        f"Interests: {trip.interests or 'not specified'}"
    )


def _profile_context(profile: TravelerProfile | None) -> str:
    if profile is None:
        return "No saved traveler profile."
    return profile.model_dump_json(exclude_none=True)


async def create_itinerary(
    trip: TripRequest, profile: TravelerProfile | None
) -> str:
    model = _chat_model()

    async def plan_node(state: PlannerState) -> dict:
        response = await model.ainvoke(
            [
                SystemMessage(
                    content=(
                        "You are a careful travel-planning assistant. Create a "
                        "practical, day-by-day draft itinerary using the trip "
                        "request and traveler context. Respect dietary, "
                        "accessibility, and health constraints without making "
                        "medical claims. Clearly mark assumptions and suggest "
                        "checking current opening hours, prices, transport, and "
                        "safety advisories. Do not claim to have searched live "
                        "inventory, booked anything, or verified visa rules. "
                        "Do not repeat sensitive health details unless needed "
                        "to explain an accommodation."
                    )
                ),
                HumanMessage(
                    content=(
                        f"Trip request:\n{state['request']}\n\n"
                        f"Traveler preferences:\n{state['traveler_context']}"
                    )
                ),
            ]
        )
        content = response.content
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("The configured model returned an empty itinerary.")
        return {"itinerary": content}

    builder = StateGraph(PlannerState)
    builder.add_node("plan", plan_node)
    builder.add_edge(START, "plan")
    builder.add_edge("plan", END)
    graph = builder.compile()
    result = await graph.ainvoke(
        {
            "request": _trip_prompt(trip),
            "traveler_context": _profile_context(profile),
            "itinerary": "",
        }
    )
    return result["itinerary"]
