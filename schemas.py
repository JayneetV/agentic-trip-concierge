from typing import List, Optional, Literal
from pydantic import BaseModel, Field


# ==========================================
# 1. USER INPUT & DECOMPOSITION SCHEMAS
# ==========================================
class UserPreferences(BaseModel):
    origin: str = Field(..., description="Departure city or station (e.g., 'Delhi', 'Mumbai')")
    destination: str = Field(..., description="Destination city or station (e.g., 'Jaipur', 'Goa')")
    start_date: str = Field(..., description="Departure date in YYYY-MM-DD format")
    end_date: str = Field(..., description="Return date in YYYY-MM-DD format")
    total_budget_inr: float = Field(..., description="Total budget limit in Indian Rupees (INR, ₹)")
    vibe_and_style: List[str] = Field(
        default_factory=list, 
        description="Preferences like ['heritage', 'local food', 'nature', 'budget-friendly']"
    )


# ==========================================
# 2. SUB-AGENT OUTPUT SCHEMAS
# ==========================================
class FlightOption(BaseModel):
    airline: str = Field(..., description="Name of airline")
    flight_number: str = Field(..., description="Flight designation code")
    departure_time: str = Field(..., description="YYYY-MM-DD HH:MM format")
    arrival_time: str = Field(..., description="YYYY-MM-DD HH:MM format")
    price_inr: float = Field(..., description="Price per ticket in INR (₹)")
    layovers: int = Field(default=0, description="Number of layovers")
    baggage_included: bool = Field(default=True, description="Whether carry-on/checked bag is included")


class TrainOption(BaseModel):
    train_name_or_number: str = Field(..., description="Name or train number (e.g., '12951 / Rajdhani Express')")
    departure_station: str = Field(default="Origin Station", description="Departure railway station")
    arrival_station: str = Field(default="Destination Station", description="Arrival railway station")
    departure_time: str = Field(..., description="YYYY-MM-DD HH:MM format")
    arrival_time: str = Field(..., description="YYYY-MM-DD HH:MM format")
    price_inr: float = Field(..., description="Price per ticket in INR (₹)")
    class_type: str = Field(default="3A", description="Travel class (e.g., '1A', '2A', '3A', 'SL', 'CC')")
    duration: Optional[str] = Field(None, description="Journey duration e.g. '16h 30m'")


class HotelOption(BaseModel):
    name: str = Field(..., description="Property/Hotel name")
    address: str = Field(default="Central Location", description="Street address or neighborhood")
    location: Optional[str] = Field(default="Central Location", description="City or area location")
    nightly_rate_inr: float = Field(default=2000.0, description="Cost per night in INR (₹)")
    price_per_night_inr: Optional[float] = Field(default=None, description="Nightly rate in INR (₹)")
    total_cost_inr: Optional[float] = Field(default=None, description="Total cost for full stay length in INR (₹)")
    check_in_start_time: str = Field(default="15:00", description="Earliest check-in time, e.g., '15:00'")
    check_in_end_time: Optional[str] = Field(None, description="Latest check-in time (None if 24/7 desk)")
    walkability_score: Optional[int] = Field(None, ge=0, le=100, description="Score from 0 to 100")
    highlights: List[str] = Field(default_factory=list, description="Key amenities or neighborhood perks")
    amenities: List[str] = Field(default_factory=list, description="List of amenities")
    rating: Optional[str] = Field(default="4.2", description="Guest rating e.g. '4.5'")


class ActivityOption(BaseModel):
    name: str = Field(..., description="Activity or spot name")
    category: str = Field(default="Sightseeing", description="Category e.g., 'Culture', 'Food', 'Outdoors'")
    estimated_cost_inr: float = Field(default=500.0, description="Estimated cost per person in INR (₹)")
    cost_inr: Optional[float] = Field(default=None, description="Estimated cost in INR")
    duration: Optional[str] = Field(default="2-3 hours", description="Duration of activity")
    vibe_match: Optional[str] = Field(default="Great fit", description="Vibe match tag")
    description: Optional[str] = Field(default="", description="Short description of the activity")
    indoor_or_outdoor: Literal["indoor", "outdoor", "both"] = Field(default="both", description="Location environment")
    recommended_time_slot: str = Field(default="Flexible", description="e.g., 'Morning', 'Afternoon', 'Evening'")


# ==========================================
# 3. EVALUATOR & CONFLICT SCHEMAS
# ==========================================
class LogisticConflict(BaseModel):
    conflict_type: Literal["BUDGET", "TIMING", "WEATHER", "LOCATION"] = Field(...)
    description: str = Field(..., description="Explanation of why this violates travel feasibility")
    target_agent: Literal["flight_agent", "train_agent", "hotel_agent", "experience_agent"] = Field(
        ..., description="Which worker agent needs to adjust its query"
    )
    suggested_action: str = Field(..., description="Concrete instruction for re-searching")


class EvaluationResult(BaseModel):
    is_feasible: bool = Field(..., description="True if no blocking conflicts remain")
    conflicts: List[LogisticConflict] = Field(default_factory=list)