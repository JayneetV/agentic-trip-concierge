from typing import Literal
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END

load_dotenv()

from state import TravelState
from agents import (
    intent_decomposer_node,
    flight_agent_node,
    train_agent_node,
    hotel_agent_node,
    experience_agent_node,
    replan_node
)
from evaluator import evaluator_node, synthesis_node

# Maximum loop limit to prevent infinite spending or execution cycles
MAX_ITERATIONS = 3


# ==========================================
# 1. CONDITIONAL ROUTER FUNCTION
# ==========================================
def route_evaluator(state: TravelState) -> Literal["synthesis", "replan"]:
    """
    Determines whether to output the final proposal or loop back to worker sub-agents.
    Routes to 'replan' (not directly to agents) so iteration_count gets incremented.
    """
    is_feasible = state.get("is_feasible", False)
    iteration_count = state.get("iteration_count", 0)
    
    print(f"\n[ROUTER CHECK] Iteration: {iteration_count}/{MAX_ITERATIONS} | Feasible: {is_feasible}")
    
    if is_feasible or iteration_count >= MAX_ITERATIONS:
        if iteration_count >= MAX_ITERATIONS and not is_feasible:
            print("[!] Reached max iterations without perfect feasibility. Proceeding to best-effort proposal.")
        return "synthesis"
    
    print("[~] Conflicts detected! Looping back to Sub-Agents with feedback...")
    return "replan"


# ==========================================
# 2. BUILD THE GRAPH
# ==========================================
builder = StateGraph(TravelState)

# Add Nodes
builder.add_node("intent_decomposer", intent_decomposer_node)
builder.add_node("flight_agent", flight_agent_node)
builder.add_node("train_agent", train_agent_node)
builder.add_node("hotel_agent", hotel_agent_node)
builder.add_node("experience_agent", experience_agent_node)
builder.add_node("evaluator", evaluator_node)
builder.add_node("replan", replan_node)
builder.add_node("synthesis", synthesis_node)

# Define Graph Flow
# START -> Intent Decomposer
builder.add_edge(START, "intent_decomposer")

# Intent Decomposer -> Parallel Sub-Agent Execution (Flights, Trains, Hotels, Activities)
builder.add_edge("intent_decomposer", "flight_agent")
builder.add_edge("intent_decomposer", "train_agent")
builder.add_edge("intent_decomposer", "hotel_agent")
builder.add_edge("intent_decomposer", "experience_agent")

# Parallel Sub-Agents -> Evaluator Node
builder.add_edge("flight_agent", "evaluator")
builder.add_edge("train_agent", "evaluator")
builder.add_edge("hotel_agent", "evaluator")
builder.add_edge("experience_agent", "evaluator")

# Evaluator -> Conditional Router
builder.add_conditional_edges(
    "evaluator",
    route_evaluator,
    {
        "synthesis": "synthesis",
        "replan": "replan",
    }
)

# Replan -> Parallel Sub-Agent Re-Execution (all 4 agents get feedback)
builder.add_edge("replan", "flight_agent")
builder.add_edge("replan", "train_agent")
builder.add_edge("replan", "hotel_agent")
builder.add_edge("replan", "experience_agent")

# Synthesis -> END
builder.add_edge("synthesis", END)

# Compile into executable graph
app = builder.compile()