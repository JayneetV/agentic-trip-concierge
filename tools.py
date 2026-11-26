import os
from typing import List
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

# Initialize Tavily client if API key exists
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
tavily_client = TavilyClient(api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None


def execute_web_search(query: str, max_results: int = 5) -> str:
    """
    Executes a web search query via Tavily API.
    Falls back to structured context if no API key is set or if rate-limited.
    """
    # Re-check API key at runtime if updated in environment
    active_key = os.getenv("TAVILY_API_KEY")
    client = TavilyClient(api_key=active_key) if active_key else None

    if client:
        try:
            response = client.search(
                query=query, 
                max_results=max_results,
                search_depth="advanced"
            )
            results = response.get("results", [])
            if results:
                formatted = []
                for r in results:
                    formatted.append(f"Title: {r.get('title')}\nURL: {r.get('url')}\nSnippet: {r.get('content')}\n---")
                return "\n".join(formatted)
        except Exception as e:
            print(f"[!] Tavily search warning: {e}. Falling back to estimated web context.")
    
    # Fallback context providing standard realistic travel information for parsing
    return (
        f"Travel search result for: {query}\n"
        f"Available options include popular direct and connecting transit services, standard 3-star and boutique hotels "
        f"ranging from 1500 to 5000 INR per night, and key local tourist attractions, sightseeing spots, and cultural venues."
    )


# ==========================================
# SEARCH WRAPPERS FOR SPECIFIC AGENTS
# ==========================================

def search_flights_tool(origin: str, destination: str, date: str) -> str:
    """
    Constructs an optimized query to search for flights with price in INR (Rupees).
    """
    query = f"flights from {origin} to {destination} on {date} ticket prices INR rupees schedule airline departure"
    return execute_web_search(query, max_results=5)


def search_trains_tool(origin: str, destination: str, date: str) -> str:
    """
    Constructs an optimized query to search for train routes/schedules and ticket prices in INR (Rupees).
    """
    query = f"trains from {origin} to {destination} on {date} IRCTC express Rajdhani Shatabdi ticket fare INR rupees class 3A 2A 1A schedule"
    return execute_web_search(query, max_results=5)


def search_hotels_tool(destination: str, check_in: str, check_out: str, vibe: List[str]) -> str:
    """
    Constructs an optimized query to search for lodging options based on location and style in INR (Rupees).
    """
    vibes_str = ", ".join(vibe) if vibe else "good location"
    query = f"hotels resorts in {destination} check-in {check_in} check-out {check_out} {vibes_str} nightly rates INR rupees policies reviews"
    return execute_web_search(query, max_results=5)


def search_activities_tool(destination: str, dates: str, vibe: List[str]) -> str:
    """
    Constructs an optimized query for activities, events, and local weather forecasts with prices in INR (Rupees).
    """
    vibes_str = ", ".join(vibe) if vibe else "top highlights"
    query = f"things to do in {destination} during {dates} weather forecast {vibes_str} opening hours ticket price INR rupees"
    return execute_web_search(query, max_results=5)