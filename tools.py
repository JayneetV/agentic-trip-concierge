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
    Falls back to a structured placeholder if no API key is set.
    """
    if tavily_client:
        try:
            response = tavily_client.search(
                query=query, 
                max_results=max_results,
                search_depth="advanced"
            )
            # Format results into readable text block
            results = response.get("results", [])
            formatted = []
            for r in results:
                formatted.append(f"Title: {r.get('title')}\nURL: {r.get('url')}\nSnippet: {r.get('content')}\n---")
            return "\n".join(formatted)
        except Exception as e:
            return f"Error executing search: {str(e)}"
    
    # Fallback response for offline or unauthenticated testing
    return f"[MOCK SEARCH RESULTS FOR QUERY: '{query}']\nReturned search snippets for testing."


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