# Agentic Trip Concierge

An autonomous multi-agent travel planning engine powered by **LangGraph** that
orchestrates parallel sub-agents for flights, trains, hotels, and activities with a
**self-correcting evaluation loop** to produce end-to-end trip itineraries priced in **Indian Rupees (INR, ₹)**.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            LangGraph Workflow                              │
│                                                                             │
│  START                                                                      │
│    │                                                                        │
│    ▼                                                                        │
│  ┌──────────────────┐                                                       │
│  │ Intent Decomposer│  ← Splits budget (INR), sets search_queries           │
│  └──────────────────┘                                                       │
│    │       │       │       │                                                │
│    ▼       ▼       ▼       ▼          (parallel fan-out)                    │
│  ┌───────┐┌───────┐┌───────┐┌──────────┐                                   │
│  │Flight ││ Train ││ Hotel ││Experience│  ← Web search + LLM parse (INR ₹) │
│  │ Agent ││ Agent ││ Agent ││  Agent   │                                    │
│  └───────┘└───────┘└───────┘└──────────┘                                   │
│    │       │       │       │                                                │
│    ▼       ▼       ▼       ▼          (join)                                │
│  ┌──────────────────┐                                                       │
│  │    Evaluator     │  ← Budget check (INR) + LLM conflict detection        │
│  └──────────────────┘                                                       │
│    │                                                                        │
│    ├── feasible ──────► ┌───────────┐                                       │
│    │                    │ Synthesis │ ──► END (Markdown proposal in ₹)     │
│    │                    └───────────┘                                       │
│    │                                                                        │
│    └── conflicts ─────► ┌─────────┐                                         │
│                         │ Replan  │  ← Increments iteration_count          │
│                         └─────────┘                                         │
│                           │ │ │ │                                           │
│                           ▼ ▼ ▼ ▼    (parallel re-execution)               │
│                         [Flight, Train, Hotel, Experience agents]           │
│                           │ │ │ │                                           │
│                           ▼ ▼ ▼ ▼                                           │
│                         Evaluator  (loop up to MAX_ITERATIONS=3)           │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Key Design Features

1. **Multi-Modal Transport**: Simultaneously searches and evaluates both **Flight** options and **Train** options (IRCTC, Rajdhani, Shatabdi, Vande Bharat, etc.).
2. **INR Currency Standardization**: All budget inputs, search tool queries, output schemas (`price_inr`), evaluations, and synthesized markdown reports use **Indian Rupees (INR / ₹)**.
3. **Parallel Sub-Agent Fan-Out**: 4 sub-agents (Flights, Trains, Hotels, Experiences) run concurrently via LangGraph.
4. **Replan Node**: Manages feedback loops and increments `iteration_count` across all agents.
5. **Structured Parsing with Fallback**: LLM parser uses `with_structured_output()` with a regex/json fallback extractor for maximum resilience.

---

## File-by-File Responsibility Map

| File | Role | Key Exports |
|------|------|-------------|
| `main.py` | Entry point. Defines `UserPreferences` in INR and invokes the graph. | `run_concierge()` |
| `config.py` | Centralized LLM configuration. Reads `LLM_PROVIDER` / `LLM_MODEL` from `.env`. | `llm`, `eval_llm` |
| `schemas.py` | Pydantic models for all structured data contracts (in INR). | `UserPreferences`, `FlightOption`, `TrainOption`, `HotelOption`, `ActivityOption`, `EvaluationResult`, `LogisticConflict` |
| `state.py` | `TypedDict` defining the LangGraph state shape. | `TravelState` |
| `graph.py` | Builds and compiles the LangGraph `StateGraph`. Defines the conditional router. | `app` (compiled graph) |
| `agents.py` | All graph node functions: decomposer, 4 sub-agents, replan. | `intent_decomposer_node`, `flight_agent_node`, `train_agent_node`, `hotel_agent_node`, `experience_agent_node`, `replan_node` |
| `evaluator.py` | Evaluator node (cost check in INR + LLM conflict detection) and synthesis node. | `evaluator_node`, `synthesis_node` |
| `parser.py` | LLM-powered structured extraction from raw search text with JSON fallback. | `parse_search_results_with_llm` |
| `tools.py` | Web search wrappers for flights, trains, hotels, and activities using Tavily API. | `search_flights_tool`, `search_trains_tool`, `search_hotels_tool`, `search_activities_tool` |
| `display.py` | Rich-formatted console output (banner, status, markdown rendering). | `print_banner`, `print_status_update`, `print_final_proposal` |

---

## How to Run

```bash
# Install dependencies
uv sync

# Run the concierge
uv run python main.py
```
