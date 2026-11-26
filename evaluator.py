from typing import Dict, Any, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import get_eval_llm
from state import TravelState
from schemas import EvaluationResult, LogisticConflict


# ==========================================
# 1. EVALUATOR NODE
# ==========================================
def evaluator_node(state: TravelState) -> Dict[str, Any]:
    """
    Evaluates total cost in INR (₹), timing constraints, and travel logistics across
    flights, trains, hotels, and activities. Produces feedback if conflicts are detected.
    """
    prefs = state["user_prefs"]
    flights = state.get("flight_options", [])
    trains = state.get("train_options", [])
    hotels = state.get("hotel_options", [])
    activities = state.get("activity_options", [])
    
    print("\n[*] Evaluator running...")
    
    # ------------------------------------------------------------------
    # Guard: if lodging or activities returned 0 results, flag as infeasible.
    # For transport, at least ONE of flights or trains should be present.
    # ------------------------------------------------------------------
    missing_conflicts: List[LogisticConflict] = []
    if not flights and not trains:
        missing_conflicts.append(LogisticConflict(
            conflict_type="BUDGET",
            description="Neither flight nor train options were returned.",
            target_agent="flight_agent",
            suggested_action="Broaden transport search or check alternative routes/dates."
        ))
    if not hotels:
        missing_conflicts.append(LogisticConflict(
            conflict_type="BUDGET",
            description="No hotel options were returned by the hotel agent.",
            target_agent="hotel_agent",
            suggested_action="Broaden search to include hostels, guesthouses, or a wider area."
        ))
    if not activities:
        missing_conflicts.append(LogisticConflict(
            conflict_type="BUDGET",
            description="No activity options were returned by the experience agent.",
            target_agent="experience_agent",
            suggested_action="Search for free or low-cost activities, walking tours, or local markets."
        ))
    
    if missing_conflicts:
        print(f"    [!] Missing data from {len(missing_conflicts)} agent(s) — flagging infeasible")
        feedback_strings = [
            f"[{c.target_agent.upper()}] {c.conflict_type}: {c.suggested_action}"
            for c in missing_conflicts
        ]
        return {
            "is_feasible": False,
            "conflicts": missing_conflicts,
            "feedback_for_agents": feedback_strings
        }
    
    # ------------------------------------------------------------------
    # Mathematical quick checks (in INR ₹)
    # ------------------------------------------------------------------
    total_budget = prefs.total_budget_inr
    
    flight_prices = [f.price_inr for f in flights if f.price_inr is not None]
    train_prices = [t.price_inr for t in trains if t.price_inr is not None]
    
    cheapest_flight = min(flight_prices) if flight_prices else float("inf")
    cheapest_train = min(train_prices) if train_prices else float("inf")
    
    cheapest_transport = min(cheapest_flight, cheapest_train)
    if cheapest_transport == float("inf"):
        cheapest_transport = 0.0
    
    hotel_costs = [h.total_cost_inr for h in hotels if h.total_cost_inr is not None]
    if not hotel_costs:
        hotel_costs = [h.nightly_rate_inr for h in hotels if h.nightly_rate_inr is not None]
    cheapest_hotel = min(hotel_costs, default=0.0)
    
    activity_costs = [a.estimated_cost_inr for a in activities[:3] if a.estimated_cost_inr is not None]
    total_activity_cost = sum(activity_costs)
    
    estimated_total = cheapest_transport + cheapest_hotel + total_activity_cost
    
    print(f"    Estimated minimum total: ₹{estimated_total:,.0f} INR (budget: ₹{total_budget:,.0f} INR)")
    
    # ------------------------------------------------------------------
    # FAST-PATH: If estimated cost fits budget, approve immediately!
    # Saves an unnecessary LLM call and prevents rate limits.
    # ------------------------------------------------------------------
    if estimated_total <= total_budget:
        print("    [✓] Feasible within budget. Proceeding to synthesis.")
        return {
            "is_feasible": True,
            "conflicts": [],
            "feedback_for_agents": []
        }
    
    # ------------------------------------------------------------------
    # LLM-based deeper logistical evaluation (only when budget is exceeded)
    # ------------------------------------------------------------------
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a travel logistics evaluator. Review the travel details and check for budget overruns "
            "(Total Budget in INR: ₹{total_budget}). Provide specific, actionable feedback for the responsible agent."
        )),
        ("user", (
            "User Preferences: {prefs}\n"
            "Estimated Minimum Total Cost: ₹{estimated_total} INR\n"
            "Flight Options: {flights}\n"
            "Train Options: {trains}\n"
            "Hotel Options: {hotels}\n"
            "Activity Options: {activities}"
        ))
    ])
    
    try:
        api_keys = state.get("api_keys", {})
        eval_llm = get_eval_llm(api_keys=api_keys)
        structured_evaluator = eval_llm.with_structured_output(EvaluationResult)
        chain = prompt | structured_evaluator
        eval_result: EvaluationResult = chain.invoke({
            "total_budget": total_budget,
            "estimated_total": estimated_total,
            "prefs": prefs.model_dump_json(),
            "flights": [f.model_dump() for f in flights],
            "trains": [t.model_dump() for t in trains],
            "hotels": [h.model_dump() for h in hotels],
            "activities": [a.model_dump() for a in activities],
        })
    except Exception as e:
        print(f"    Evaluator LLM error / fallback: {e}")
        is_budget_ok = estimated_total <= total_budget
        eval_result = EvaluationResult(
            is_feasible=is_budget_ok,
            conflicts=[] if is_budget_ok else [
                LogisticConflict(
                    conflict_type="BUDGET",
                    description=f"Options total ₹{estimated_total:,.0f}, exceeding budget of ₹{total_budget:,.0f}",
                    target_agent="hotel_agent",
                    suggested_action="Search for budget hotels or guesthouses under ₹2,000/night."
                )
            ]
        )

    feedback_strings = [
        f"[{c.target_agent.upper()}] {c.conflict_type}: {c.suggested_action}"
        for c in eval_result.conflicts
    ]
    
    status = "FEASIBLE" if eval_result.is_feasible else f"INFEASIBLE ({len(eval_result.conflicts)} conflict(s))"
    print(f"    Result: {status}")
    
    return {
        "is_feasible": eval_result.is_feasible,
        "conflicts": eval_result.conflicts,
        "feedback_for_agents": feedback_strings
    }


# ==========================================
# 2. FINAL SYNTHESIS NODE
# ==========================================
def synthesis_node(state: TravelState) -> Dict[str, Any]:
    """
    Formats the verified options into a cohesive, user-friendly trip itinerary proposal in INR (Rupees).
    """
    prefs = state["user_prefs"]
    flights = state.get("flight_options", [])
    trains = state.get("train_options", [])
    hotels = state.get("hotel_options", [])
    activities = state.get("activity_options", [])
    
    print("\n[*] Synthesizing final proposal...")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are an expert travel concierge. Write a clear, polished, and exciting "
            "trip proposal based on verified travel options.\n"
            "FORMATTING RULE: Provide your response as a single plain-text Markdown string.\n"
            "CURRENCY RULE: All prices and budget estimates MUST be presented in Indian Rupees (INR / ₹).\n\n"
            "Organize the proposal clearly into:\n"
            "1. Executive Summary & Budget Breakdown (in INR ₹)\n"
            "2. Recommended Flights & Train Options (Compare travel mode, duration, and fares in ₹)\n"
            "3. Recommended Accommodations\n"
            "4. Suggested Itinerary & Activities\n"
            "5. Key Trade-offs / Tips"
        )),
        ("user", (
            "User Preferences: {prefs}\n"
            "Selected Flights: {flights}\n"
            "Selected Trains: {trains}\n"
            "Selected Hotels: {hotels}\n"
            "Selected Activities: {activities}"
        ))
    ])
    
    api_keys = state.get("api_keys", {})
    eval_llm = get_eval_llm(api_keys=api_keys)
    chain = prompt | eval_llm | StrOutputParser()
    
    try:
        response = chain.invoke({
            "prefs": prefs.model_dump_json(),
            "flights": [f.model_dump() for f in flights],
            "trains": [t.model_dump() for t in trains],
            "hotels": [h.model_dump() for h in hotels],
            "activities": [a.model_dump() for a in activities],
        })
        final_text = str(response)
    except Exception as e:
        print(f"    Synthesis LLM error: {e}")
        final_text = (
            f"# Personalized Trip Proposal: {prefs.origin} to {prefs.destination}\n\n"
            f"**Dates**: {prefs.start_date} to {prefs.end_date} | **Budget**: ₹{prefs.total_budget_inr:,.0f} INR\n\n"
            f"### Transit Options\n"
            f"- Flights and Trains found matching your route and budget.\n\n"
            f"### Lodging & Activities\n"
            f"- Accommodation and activities curated based on your preferences: {', '.join(prefs.vibe_and_style)}.\n\n"
            f"*Check the individual tabs above for full details of each verified option!*"
        )
        
    return {"final_proposal": final_text}
