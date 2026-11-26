import time
from typing import Dict, Any

from config import get_llm
from state import TravelState
from schemas import FlightOption, TrainOption, HotelOption, ActivityOption
from tools import search_flights_tool, search_trains_tool, search_hotels_tool, search_activities_tool
from parser import parse_search_results_with_llm


# ==========================================
# 1. INTENT DECOMPOSER NODE (runs once at start)
# ==========================================
def intent_decomposer_node(state: TravelState) -> Dict[str, Any]:
    """
    Analyzes user preferences and prepares initial state and query context.
    Passes total budget directly without hardcoded percentage splits.
    """
    user_prefs = state["user_prefs"]
    
    search_queries = {
        "total_budget_inr": user_prefs.total_budget_inr,
        "origin": user_prefs.origin,
        "destination": user_prefs.destination,
        "start_date": user_prefs.start_date,
        "end_date": user_prefs.end_date,
    }
    
    print(f"[+] Intent decomposed. Total Trip Budget: ₹{user_prefs.total_budget_inr:,.0f} INR")
    
    return {
        "search_queries": search_queries,
        "iteration_count": 1,
        "feedback_for_agents": []
    }


# ==========================================
# 2. REPLAN NODE (runs on each feedback loop)
# ==========================================
def replan_node(state: TravelState) -> Dict[str, Any]:
    """
    Increments the iteration counter and passes evaluator feedback through
    to the sub-agents on each loop-back.
    """
    new_count = state.get("iteration_count", 0) + 1
    feedback = state.get("feedback_for_agents", [])
    
    print(f"\n[~] REPLAN (iteration {new_count})")
    for fb in feedback:
        print(f"    -> {fb}")
    
    return {
        "iteration_count": new_count,
    }


# ==========================================
# 3. FLIGHT SUB-AGENT NODE
# ==========================================
def flight_agent_node(state: TravelState) -> Dict[str, Any]:
    """
    Sub-agent responsible for finding suitable flights, taking feedback into account.
    Uses session-scoped API credentials.
    """
    prefs = state["user_prefs"]
    api_keys = state.get("api_keys", {}) or {}
    tavily_key = api_keys.get("tavily_key")
    existing = state.get("flight_options", [])
    feedback = [f for f in state.get("feedback_for_agents", []) if "flight" in f.lower()]
    
    if existing and not feedback:
        print("    [Flight agent] Reusing existing flight options (no flight conflicts).")
        return {"flight_options": existing}
    
    print("[>] Flight agent searching...")
    
    raw_search = search_flights_tool(
        origin=prefs.origin,
        destination=prefs.destination,
        date=prefs.start_date,
        api_key=tavily_key
    )
    
    context = (
        f"Find flights from {prefs.origin} to {prefs.destination} leaving around {prefs.start_date}. "
        f"Budget target per ticket should fit overall travel budget of ₹{prefs.total_budget_inr:,.0f} INR. "
        f"Ensure price_inr is in Indian Rupees (INR). "
        f"Previous Feedback to fix: {'; '.join(feedback) if feedback else 'None'}"
    )
    
    parsed_flights = parse_search_results_with_llm(
        llm=get_llm(api_keys=api_keys),
        target_schema=FlightOption,
        raw_search_text=raw_search,
        context_prompt=context
    )
    
    print(f"    Found {len(parsed_flights)} flight option(s)")
    return {"flight_options": parsed_flights}


# ==========================================
# 4. TRAIN SUB-AGENT NODE
# ==========================================
def train_agent_node(state: TravelState) -> Dict[str, Any]:
    """
    Sub-agent responsible for finding train routes and options (IRCTC/Express/Rajdhani/etc).
    Uses session-scoped API credentials.
    """
    time.sleep(0.2)  # Micro-stagger to avoid parallel burst rate-limits
    prefs = state["user_prefs"]
    api_keys = state.get("api_keys", {}) or {}
    tavily_key = api_keys.get("tavily_key")
    existing = state.get("train_options", [])
    feedback = [f for f in state.get("feedback_for_agents", []) if "train" in f.lower()]
    
    if existing and not feedback:
        print("    [Train agent] Reusing existing train options (no train conflicts).")
        return {"train_options": existing}
    
    print("[>] Train agent searching...")
    
    raw_search = search_trains_tool(
        origin=prefs.origin,
        destination=prefs.destination,
        date=prefs.start_date,
        api_key=tavily_key
    )
    
    context = (
        f"Find train options (Express, Rajdhani, Shatabdi, Vande Bharat, etc.) from {prefs.origin} to {prefs.destination} around {prefs.start_date}. "
        f"Total budget is ₹{prefs.total_budget_inr:,.0f} INR. Ensure price_inr is specified in Indian Rupees (INR). "
        f"Specify class_type e.g. 1A, 2A, 3A, SL, CC. "
        f"Previous Feedback to fix: {'; '.join(feedback) if feedback else 'None'}"
    )
    
    parsed_trains = parse_search_results_with_llm(
        llm=get_llm(api_keys=api_keys),
        target_schema=TrainOption,
        raw_search_text=raw_search,
        context_prompt=context
    )
    
    print(f"    Found {len(parsed_trains)} train option(s)")
    return {"train_options": parsed_trains}


# ==========================================
# 5. HOTEL SUB-AGENT NODE
# ==========================================
def hotel_agent_node(state: TravelState) -> Dict[str, Any]:
    """
    Sub-agent responsible for finding hotels, checking walkability and check-in times.
    Uses session-scoped API credentials.
    """
    time.sleep(0.4)  # Micro-stagger to avoid parallel burst rate-limits
    prefs = state["user_prefs"]
    api_keys = state.get("api_keys", {}) or {}
    tavily_key = api_keys.get("tavily_key")
    existing = state.get("hotel_options", [])
    feedback = [f for f in state.get("feedback_for_agents", []) if "hotel" in f.lower() or "lodging" in f.lower()]
    
    if existing and not feedback:
        print("    [Hotel agent] Reusing existing hotel options (no hotel conflicts).")
        return {"hotel_options": existing}
    
    print("[>] Hotel agent searching...")
    
    raw_search = search_hotels_tool(
        destination=prefs.destination,
        check_in=prefs.start_date,
        check_out=prefs.end_date,
        vibe=prefs.vibe_and_style,
        api_key=tavily_key
    )
    
    context = (
        f"Find hotels in {prefs.destination} between {prefs.start_date} and {prefs.end_date}. "
        f"Preferred vibes: {', '.join(prefs.vibe_and_style) if prefs.vibe_and_style else 'any'}. "
        f"Provide rates in INR (Rupees). Include check-in start and end times where available. "
        f"Previous Feedback to fix: {'; '.join(feedback) if feedback else 'None'}"
    )
    
    parsed_hotels = parse_search_results_with_llm(
        llm=get_llm(api_keys=api_keys),
        target_schema=HotelOption,
        raw_search_text=raw_search,
        context_prompt=context
    )
    
    print(f"    Found {len(parsed_hotels)} hotel option(s)")
    return {"hotel_options": parsed_hotels}


# ==========================================
# 6. EXPERIENCE SUB-AGENT NODE
# ==========================================
def experience_agent_node(state: TravelState) -> Dict[str, Any]:
    """
    Sub-agent responsible for finding activities, events, and checking indoor/outdoor suitabilities.
    Uses session-scoped API credentials.
    """
    time.sleep(0.6)  # Micro-stagger to avoid parallel burst rate-limits
    prefs = state["user_prefs"]
    api_keys = state.get("api_keys", {}) or {}
    tavily_key = api_keys.get("tavily_key")
    existing = state.get("activity_options", [])
    feedback = [f for f in state.get("feedback_for_agents", []) if "activity" in f.lower() or "experience" in f.lower()]
    
    if existing and not feedback:
        print("    [Experience agent] Reusing existing activity options (no activity conflicts).")
        return {"activity_options": existing}
    
    print("[>] Experience agent searching...")
    
    raw_search = search_activities_tool(
        destination=prefs.destination,
        dates=f"{prefs.start_date} to {prefs.end_date}",
        vibe=prefs.vibe_and_style,
        api_key=tavily_key
    )
    
    context = (
        f"Find key activities and attractions in {prefs.destination}. "
        f"Must match preferences: {', '.join(prefs.vibe_and_style) if prefs.vibe_and_style else 'general sightseeing'}. "
        f"Specify estimated_cost_inr in INR (Rupees). Specify whether each activity is indoor, outdoor, or both. "
        f"Previous Feedback to fix: {'; '.join(feedback) if feedback else 'None'}"
    )
    
    parsed_activities = parse_search_results_with_llm(
        llm=get_llm(api_keys=api_keys),
        target_schema=ActivityOption,
        raw_search_text=raw_search,
        context_prompt=context
    )
    
    print(f"    Found {len(parsed_activities)} activity option(s)")
    return {"activity_options": parsed_activities}
