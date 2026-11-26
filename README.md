# ✈️ Autonomous Multi-Agent Trip Concierge

![Python](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange)
![Docker](https://img.shields.io/badge/Container-Docker-2496ED?logo=docker)
![AWS](https://img.shields.io/badge/Cloud-AWS%20EC2-FF9900?logo=amazon-aws)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit)

An autonomous multi-agent travel planning and logistics engine powered by **LangGraph** and deployed on **AWS EC2**. It orchestrates parallel sub-agents for flights, trains, hotels, and activities with a **self-correcting evaluation and replanning loop** to synthesize end-to-end trip itineraries.

---

## 🏗️ System & Multi-Agent Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            LangGraph Workflow                              │
│                                                                             │
│  START                                                                      │
│    │                                                                        │
│    ▼                                                                        │
│  ┌──────────────────┐                                                       │
│  │ Intent Decomposer│  ← Analyzes budget & constraints, sets search_queries │
│  └──────────────────┘                                                       │
│    │       │       │       │                                                │
│    ▼       ▼       ▼       ▼          (parallel fan-out)                    │
│  ┌───────┐┌───────┐┌───────┐┌──────────┐                                   │
│  │Flight ││ Train ││ Hotel ││Experience│  ← Tavily search + LLM parse (₹)   │
│  │ Agent ││ Agent ││ Agent ││  Agent   │                                    │
│  └───────┘└───────┘└───────┘└──────────┘                                   │
│    │       │       │       │                                                │
│    ▼       ▼       ▼       ▼          (join)                                │
│  ┌──────────────────┐                                                       │
│  │    Evaluator     │  ← Mathematical check + LLM logistical conflict check │
│  └──────────────────┘                                                       │
│    │                                                                        │
│    ├── feasible ──────► ┌───────────┐                                       │
│    │                    │ Synthesis │ ──► END (Formatted Proposal in ₹)     │
│    │                    └───────────┘                                       │
│    │                                                                        │
│    └── conflicts ─────► ┌─────────┐                                         │
│                         │ Replan  │  ← Passes targeted agent feedback       │
│                         └─────────┘                                         │
│                           │ │ │ │                                           │
│                           ▼ ▼ ▼ ▼    (parallel re-execution)               │
│                         [Flight, Train, Hotel, Experience agents]           │
│                           │ │ │ │                                           │
│                           ▼ ▼ ▼ ▼                                           │
│                         Evaluator  (loop up to MAX_ITERATIONS=3)           │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## ☁️ AWS Cloud Production Architecture

```
User Web Browser
      │
      ▼ HTTP (Port 8501)
┌────────────────────────────────────────────────────────┐
│  AWS Cloud (Production EC2)                           │
│  Amazon EC2 (t2.micro / t3.micro - Ubuntu 24.04 LTS)   │
│   ├── Physical Memory: 1 GB RAM                        │
│   ├── Virtual Swap: 2 GB Swapfile (prevents OOM)       │
│   │                                                    │
│   └── Docker Container (agentic-trip-concierge:latest) │
│        ├── Streamlit Web Server (:8501)                │
│        ├── LangGraph Agentic Engine                    │
│        └── Dynamic LLM Layer (Groq / Gemini / Ollama)  │
└───────────────────────────┬────────────────────────────┘
                            │ Outbound API Calls
                            ▼
              External APIs (Groq / Gemini / Tavily)
```

---

## 🌟 Key Engineering Features

1. **Autonomous Replan & Conflict Resolution**: Evaluator checks budget caps, schedule overlaps, and transit times. Only targeted sub-agents re-query upon conflict, saving ~75% API quota.
2. **Multi-Modal Transport**: Simultaneously evaluates both commercial **Flights** and Indian Railways (**Trains** — IRCTC, Rajdhani, Shatabdi, Vande Bharat).
3. **Resilient Data Extraction**: Two-tier parser with Pydantic structured output and fallback regex JSON extraction.
4. **Dynamic LLM Layer**: Hot-swap between **Groq** (fast cloud), **Google Gemini 2.0 Flash**, or local **Ollama** without restarting the application.
5. **Cloud Resource Optimization**: Fully containerized with Docker and automated Linux virtual memory (swap) management for stable 24/7 deployment on lightweight cloud instances (compatible with AWS Free Tier).

---

## 📁 File Responsibility Map

| File | Role | Key Exports |
|------|------|-------------|
| `app.py` | Interactive Streamlit Web UI with multi-tab itinerary view and dynamic key configuration. | Streamlit App |
| `main.py` | CLI entry point. Runs sample itinerary workflow with rich terminal output. | `run_concierge()` |
| `config.py` | Centralized LLM configuration supporting Groq, Gemini, and Ollama. | `get_llm()`, `llm`, `eval_llm` |
| `schemas.py` | Pydantic data contracts for user requests, transit, lodging, and conflicts. | `FlightOption`, `TrainOption`, `HotelOption`, etc. |
| `state.py` | TypedDict defining the central memory shared across all LangGraph nodes. | `TravelState` |
| `graph.py` | Builds and compiles the LangGraph StateGraph with conditional evaluator routing. | `app` |
| `agents.py` | Intent decomposer, worker sub-agents, and replan node with targeted query caching. | Node functions |
| `evaluator.py` | Math & LLM-based feasibility evaluation and final itinerary synthesis. | `evaluator_node`, `synthesis_node` |
| `parser.py` | Structured Pydantic extraction from raw web search text with regex fallback. | `parse_search_results_with_llm` |
| `tools.py` | Search query builder and Tavily search integration with offline context fallback. | Search tools |
| `deploy_aws_freetier.sh` | Automated 1-command deployment script for AWS EC2 with memory optimization. | Bash deployment |

---

## 🚀 Quickstart

### Local Development

1. **Clone repository & install dependencies**:
   ```bash
   git clone <repo-url>
   cd "4 - Agentic-trip-concierge"
   pip install -r requirements.txt
   ```

2. **Configure environment keys**:
   Copy `.env.example` to `.env` and provide your keys:
   ```env
   GROQ_API_KEY=your_groq_api_key
   TAVILY_API_KEY=your_tavily_api_key
   LLM_PROVIDER=groq
   ```

3. **Run the Streamlit Web Application**:
   ```bash
   streamlit run app.py
   ```
   Or run the CLI version:
   ```bash
   python main.py
   ```

---

## ☁️ Cloud Production Deployment (AWS EC2)

Deploy the containerized application to an **AWS EC2** instance (optimized for `t2.micro` / `t3.micro` resource limits) in 3 commands:

```bash
# 1. SSH into your EC2 Ubuntu instance
ssh -i "your-key.pem" ubuntu@<YOUR_EC2_PUBLIC_IP>

# 2. Clone repo and run the automated setup script
git clone https://github.com/JayneetV/agentic-trip-concierge.git
cd agentic-trip-concierge
chmod +x deploy_aws_freetier.sh
./deploy_aws_freetier.sh
```

For the complete step-by-step walkthrough with security group configuration and cost prevention rules, see [AWS_DEPLOYMENT_GUIDE.md](file:///c:/project(AgenticAI)/4%20-%20Agentic-trip-concierge/AWS_DEPLOYMENT_GUIDE.md).
