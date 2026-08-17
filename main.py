import os
from dotenv import load_dotenv

load_dotenv()

from schemas import UserPreferences
from graph import app
from display import print_banner, print_final_proposal

def run_concierge():
    print_banner()
    
    # Define user request (in INR / Indian Rupees)
    user_request = UserPreferences(
        origin="Delhi",
        destination="Goa",
        start_date="2026-09-10",
        end_date="2026-09-17",
        total_budget_inr=40000.0,  # Total budget in INR
        vibe_and_style=["beaches", "veg food", "nature", "bike riding"]
    )
    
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
        "final_proposal": None
    }

    # Run the graph workflow
    final_output = app.invoke(initial_state)
    
    # Render formatted output
    proposal_md = final_output.get("final_proposal", "No proposal generated.")
    print_final_proposal(proposal_md)

if __name__ == "__main__":
    run_concierge()