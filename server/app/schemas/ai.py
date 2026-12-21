from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class GeneratePlanRequest(BaseModel):
    fullName: str = Field(default='Traveler', max_length=200)
    email: EmailStr | None = None
    origin: str = Field(min_length=2, max_length=500)
    destination: str = Field(default='', max_length=500)
    startDate: str = Field(default='')
    endDate: str = Field(default='')
    numberOfDays: int | None = Field(default=None, ge=1, le=30)
    budget: float = Field(default=0, ge=0)
    transportMode: str = Field(default='Auto', max_length=30)
    travelType: str = Field(default='', max_length=50)
    numberOfPeople: int = Field(default=1, ge=1, le=50)
    preferences: str = Field(default='', max_length=2000)
    startArea: str = Field(default='', max_length=200)
    budgetTier: str = Field(default='Auto', max_length=30)
    budgetTiers: list[str] = []


class PlanMatchesRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=500)
    preferences: list[str] = []
    budgetTiers: list[str] = []
    transportMode: str = Field(default='Auto', max_length=30)


class HotelModel(BaseModel):
    name: str | None = None
    price: float | None = None
    rating: float | None = None
    location: str
    tier: str | None = None
    mapsLink: str | None = None
    bookingLink: str | None = None
    photoLink: str | None = None
    imageUrl: str | None = None


class GeneratePlanResponse(BaseModel):
    itineraryId: str = ''
    weatherInsights: str = ''
    weatherAvailable: bool = False
    transportDetails: str = ''
    hotels: list[HotelModel] = []
    costPredictor: str = ''
    aiRecommendations: str = ''
    budgetSuggestions: str = ''
    suggestedDestination: str | None = None
    suggestedDestinations: list[dict[str, Any]] = []
    optimizedItinerary: dict[str, Any] = {}
    routes: list[dict[str, Any]] = []
    packages: list[dict[str, Any]] = []
    nights: int = 0
    tripType: str = ''
    startArea: str = ''
    emailSent: bool = False
    recommendedDays: int = 0
    durationNote: str = ''
    dayTrip: bool = False
    selectedTiers: list[str] = []


class ChatMessage(BaseModel):
    type: Literal['user', 'assistant']
    content: str


class ChatRequest(BaseModel):
    itineraryId: str
    question: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] | None = None


class ChatResponse(BaseModel):
    answer: str

