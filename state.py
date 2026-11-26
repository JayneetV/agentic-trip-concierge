from typing import TypedDict, List, Optional, Dict, Any
from schemas import (
    UserPreferences, 
    FlightOption, 
    TrainOption,
    HotelOption, 
    ActivityOption, 
    LogisticConflict
)


class TravelState(TypedDict):
    """
    Central memory state passed across all LangGraph nodes.
    """
    # 1. Inputs & Intent Specs
    user_prefs: UserPreferences
    search_queries: Optional[Dict[str, Any]]
    
    # 2. Accumulated Data from Sub-Agents
    flight_options: List[FlightOption]
    train_options: List[TrainOption]
    hotel_options: List[HotelOption]
    activity_options: List[ActivityOption]
    
    # 3. Conflict Detection & Execution Control
    conflicts: List[LogisticConflict]
    is_feasible: bool
    feedback_for_agents: List[str]
    iteration_count: int
    
    # 4. Final Output Proposal
    final_proposal: Optional[str]

    # 5. Session-Scoped API Credentials (isolated per browser session, never shared across devices)
    api_keys: Optional[Dict[str, str]]
