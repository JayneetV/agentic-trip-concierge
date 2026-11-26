import os
import streamlit as st
from datetime import date, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from schemas import UserPreferences
from graph import app as trip_graph

# Configure Streamlit page
st.set_page_config(
    page_title="AI Agentic Trip Concierge",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #3b82f6, #06b6d4);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #64748b;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    .option-card {
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e2e8f0;
        background-color: #f8fafc;
        margin-bottom: 0.75rem;
    }
</style>
""", unsafe_allow_html=True)

# App Header
st.markdown('<div class="main-header">✈️ Autonomous Multi-Agent Trip Concierge</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Powered by LangGraph multi-agent orchestration for Flights, Trains, Hotels, & Activities with automated budget & feasibility evaluation.</div>', unsafe_allow_html=True)

# Sidebar - Settings & Keys (Isolated per user session)
with st.sidebar:
    st.header("⚙️ Configuration")
    
    if "session_provider" not in st.session_state:
        st.session_state["session_provider"] = "gemini"
    if "session_tavily" not in st.session_state:
        st.session_state["session_tavily"] = ""
    if "session_groq" not in st.session_state:
        st.session_state["session_groq"] = ""
    if "session_gemini" not in st.session_state:
        st.session_state["session_gemini"] = ""

    selected_provider = st.selectbox(
        "🧠 LLM Provider",
        options=["gemini", "groq"],
        index=0 if st.session_state["session_provider"] == "gemini" else 1,
        help="Select which AI model provider to use"
    )
    st.session_state["session_provider"] = selected_provider

    # Notice ensuring multi-user privacy
    with st.expander("🔑 Session API Keys", expanded=True):
        st.caption("🔒 *Keys entered here are isolated to your active browser session and are never exposed or shared with other visitors.*")
        
        user_tavily = st.text_input(
            "Tavily API Key",
            value=st.session_state["session_tavily"],
            type="password",
            placeholder="tvly-...",
            help="For live web travel search"
        )
        st.session_state["session_tavily"] = user_tavily.strip()
            
        if selected_provider == "groq":
            user_groq = st.text_input(
                "Groq API Key",
                value=st.session_state["session_groq"],
                type="password",
                placeholder="gsk_..."
            )
            st.session_state["session_groq"] = user_groq.strip()
        else:
            user_gemini = st.text_input(
                "Gemini API Key",
                value=st.session_state["session_gemini"],
                type="password",
                placeholder="AIza..."
            )
            st.session_state["session_gemini"] = user_gemini.strip()
            
    st.divider()
    st.markdown("### ℹ️ About")
    st.info("""
    This app orchestrates multiple specialized sub-agents:
    - **Intent Decomposer**
    - **Flight Agent**
    - **Train Agent**
    - **Hotel Agent**
    - **Experience Agent**
    - **Evaluator & Replan Loop**
    - **Synthesis Engine**
    """)

# Main Inputs Form
with st.form("trip_request_form"):
    col1, col2 = st.columns(2)
    with col1:
        origin = st.text_input("📍 Origin City", value="Delhi", placeholder="e.g. Delhi, Mumbai, Bengaluru")
    with col2:
        destination = st.text_input("🏖️ Destination City", value="Goa", placeholder="e.g. Goa, Jaipur, Manali")

    col3, col4, col5 = st.columns([1, 1, 1])
    default_start = date.today() + timedelta(days=30)
    default_end = default_start + timedelta(days=7)
    
    with col3:
        start_date = st.date_input("📅 Departure Date", value=default_start)
    with col4:
        end_date = st.date_input("📅 Return Date", value=default_end)
    with col5:
        budget_inr = st.number_input("💰 Budget (₹ INR)", min_value=5000.0, max_value=1000000.0, value=40000.0, step=5000.0)

    vibes_selected = st.multiselect(
        "✨ Vibe & Preferences",
        options=["beaches", "veg food", "nature", "bike riding", "heritage & culture", "luxury", "budget-friendly", "nightlife", "adventure sports", "relaxation"],
        default=["beaches", "veg food", "nature", "bike riding"]
    )
    
    custom_vibes = st.text_input("Additional vibe or requirements (optional)", placeholder="e.g. sea view room, fast wifi")
    
    submit_button = st.form_submit_button("🚀 Plan My Trip with Agents", use_container_width=True)

# Trip execution handler
if submit_button:
    # Resolve keys for this session (session input or fallback server env)
    active_tavily = st.session_state.get("session_tavily") or os.getenv("TAVILY_API_KEY", "")
    active_gemini = st.session_state.get("session_gemini") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")
    active_groq = st.session_state.get("session_groq") or os.getenv("GROQ_API_KEY", "")

    if not active_tavily:
        st.error("⚠️ Please provide a `TAVILY_API_KEY` in the sidebar to enable web search for travel options.")
    elif selected_provider == "groq" and not active_groq:
        st.error("⚠️ Please provide a `GROQ_API_KEY` in the sidebar to run Groq sub-agents.")
    elif selected_provider == "gemini" and not active_gemini:
        st.error("⚠️ Please provide a `GEMINI_API_KEY` in the sidebar to run Gemini sub-agents.")
    elif start_date >= end_date:
        st.error("⚠️ Departure date must be before Return date.")
    else:
        all_vibes = list(vibes_selected)
        if custom_vibes.strip():
            all_vibes.append(custom_vibes.strip())
            
        user_request = UserPreferences(
            origin=origin.strip(),
            destination=destination.strip(),
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d"),
            total_budget_inr=float(budget_inr),
            vibe_and_style=all_vibes
        )

        # Isolated credentials passed directly through graph state
        session_keys = {
            "provider": selected_provider,
            "tavily_key": active_tavily,
            "gemini_key": active_gemini,
            "groq_key": active_groq,
        }

        initial_state = {
            "user_prefs": user_request,
            "search_queries": None,
            "flight_options": [],
            "train_options": [],
            "hotel_options": [],
            "activity_options": [],
            "conflicts": [],
            "is_feasible": False,
            "feedback_for_agents": [],
            "iteration_count": 0,
            "final_proposal": None,
            "api_keys": session_keys
        }

        with st.status("🤖 Multi-Agent Orchestration in progress...", expanded=True) as status:
            st.write("1️⃣ **Intent Decomposer**: Breaking down request and generating live search queries...")
            st.write("2️⃣ **Worker Agents**: Querying real-time flights, trains, hotels, and activities...")
            st.write("3️⃣ **Evaluator**: Checking budget constraints, scheduling feasibility, and conflict resolution...")
            
            try:
                # Invoke LangGraph workflow
                final_output = trip_graph.invoke(initial_state)
                status.update(label="✅ Trip itinerary synthesized successfully!", state="complete", expanded=False)
                
                st.session_state["trip_result"] = final_output
            except Exception as e:
                status.update(label="❌ Planning failed", state="error")
                st.error(f"Error during graph execution: {str(e)}")

# Display Results
if "trip_result" in st.session_state:
    result = st.session_state["trip_result"]
    proposal_md = result.get("final_proposal", "No proposal generated.")
    
    st.divider()
    
    tab_overview, tab_flights, tab_trains, tab_hotels, tab_activities = st.tabs([
        "📋 Complete Proposal", 
        "✈️ Flights Found", 
        "🚆 Trains Found", 
        "🏨 Hotels Found", 
        "🏄 Activities Found"
    ])
    
    with tab_overview:
        st.markdown(proposal_md)
        st.download_button(
            label="📥 Download Itinerary (.md)",
            data=proposal_md,
            file_name=f"itinerary_{origin}_{destination}.md",
            mime="text/markdown"
        )
        
    with tab_flights:
        flights = result.get("flight_options", [])
        if flights:
            for f in flights:
                # Handle pydantic object or dict
                f_data = f.model_dump() if hasattr(f, "model_dump") else (f.dict() if hasattr(f, "dict") else f)
                with st.container():
                    st.markdown(f"""
                    **{f_data.get('airline', 'Airline')}** ({f_data.get('flight_number', 'N/A')})  
                    - **Dep:** {f_data.get('departure_time')} | **Arr:** {f_data.get('arrival_time')}  
                    - **Price:** ₹{f_data.get('price_inr'):,.2f} | **Layovers:** {f_data.get('layovers', 0)} | **Baggage:** {'Included' if f_data.get('baggage_included') else 'Extra'}
                    ---
                    """)
        else:
            st.info("No explicit flight records in state.")

    with tab_trains:
        trains = result.get("train_options", [])
        if trains:
            for t in trains:
                t_data = t.model_dump() if hasattr(t, "model_dump") else (t.dict() if hasattr(t, "dict") else t)
                with st.container():
                    st.markdown(f"""
                    **{t_data.get('train_name_or_number', 'Train')}** (Class: {t_data.get('class_type', 'N/A')})  
                    - **Route:** {t_data.get('departure_station')} ➡️ {t_data.get('arrival_station')}  
                    - **Dep:** {t_data.get('departure_time')} | **Arr:** {t_data.get('arrival_time')}  
                    - **Price:** ₹{t_data.get('price_inr'):,.2f} | **Duration:** {t_data.get('duration', 'N/A')}
                    ---
                    """)
        else:
            st.info("No train options recorded.")

    with tab_hotels:
        hotels = result.get("hotel_options", [])
        if hotels:
            for h in hotels:
                h_data = h.model_dump() if hasattr(h, "model_dump") else (h.dict() if hasattr(h, "dict") else h)
                loc = h_data.get('location') or h_data.get('address', 'Central Location')
                rate = h_data.get('nightly_rate_inr') or h_data.get('price_per_night_inr', 0)
                amenities = h_data.get('highlights') or h_data.get('amenities', [])
                rating = h_data.get('rating', '4.2')
                check_in = h_data.get('check_in_start_time', '15:00')
                with st.container():
                    st.markdown(f"""
                    **{h_data.get('name', 'Hotel')}**  
                    - **Location:** {loc}  
                    - **Cost / Night:** ₹{rate:,.2f} | **Check-in:** {check_in}  
                    - **Highlights & Amenities:** {', '.join(amenities) if amenities else 'Standard amenities'}  
                    - **Rating:** {rating} ⭐  
                    ---
                    """)
        else:
            st.info("No hotel records in state.")

    with tab_activities:
        acts = result.get("activity_options", [])
        if acts:
            for a in acts:
                a_data = a.model_dump() if hasattr(a, "model_dump") else (a.dict() if hasattr(a, "dict") else a)
                cost = a_data.get('estimated_cost_inr') or a_data.get('cost_inr', 0)
                category = a_data.get('category', 'Sightseeing')
                env = a_data.get('indoor_or_outdoor', 'both').capitalize()
                slot = a_data.get('recommended_time_slot', 'Flexible')
                duration = a_data.get('duration', '2-3 hours')
                desc = a_data.get('description', '')
                with st.container():
                    st.markdown(f"""
                    **{a_data.get('name', 'Activity')}** ({category})  
                    - **Cost:** ₹{cost:,.2f} | **Setting:** {env} | **Best Time:** {slot}  
                    - **Duration:** {duration}  
                    {f"- **Details:** {desc}" if desc else ""}
                    ---
                    """)
        else:
            st.info("No activity records in state.")
