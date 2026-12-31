from datetime import date

from pydantic import BaseModel, Field, model_validator


class TravelerProfile(BaseModel):
    citizenship: str = Field(default="", max_length=100)
    passport_country: str = Field(default="", max_length=100)
    travel_style: str = Field(default="", max_length=500)
    dietary_preferences: str = Field(default="", max_length=500)
    accessibility_needs: str = Field(default="", max_length=500)
    health_notes: str = Field(default="", max_length=1000)


class TripRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=120)
    destination: str = Field(min_length=2, max_length=120)
    start_date: date
    end_date: date
    travelers: int = Field(default=1, ge=1, le=20)
    budget: str = Field(default="", max_length=100)
    interests: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def validate_trip_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after the start date.")
        return self


class ProfileResponse(BaseModel):
    profile: TravelerProfile | None
    encrypted_storage_configured: bool


class PlanResponse(BaseModel):
    itinerary: str
    visa_guidance: list[str]
    booking_integrations_connected: bool = False
