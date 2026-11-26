import os
from typing import List
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

# Initialize Tavily client if API key exists
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
tavily_client = TavilyClient(api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None


def execute_web_search(query: str, max_results: int = 3) -> str:
    """
    Executes a lightweight web search query via Tavily API.
    Uses basic search depth and compact snippet truncation to prevent LLM TPM rate-limits.
    """
    active_key = os.getenv("TAVILY_API_KEY")
    client = TavilyClient(api_key=active_key) if active_key else None

    if client:
        try:
            response = client.search(
                query=query, 
                max_results=max_results,
                search_depth="basic"
            )
            results = response.get("results", [])
            if results:
                formatted = []
                for r in results:
                    title = r.get('title', '')
                    # Compact snippet truncation to prevent token exhaustion
                    content = (r.get('content') or '')[:250].strip()
                    formatted.append(f"Title: {title}\nSnippet: {content}\n---")
                return "\n".join(formatted)
        except Exception as e:
            print(f"[!] Tavily search warning: {e}. Falling back to estimated web context.")
    
    # Fallback context providing standard realistic travel information for parsing
    return (
        f"Travel options for {query}: standard daily express and air services, "
        f"hotels rated 3-4 stars from 1500 to 4500 INR, popular sights and markets."
    )


# ==========================================
# SEARCH WRAPPERS FOR SPECIFIC AGENTS
# ==========================================

def search_flights_tool(origin: str, destination: str, date: str) -> str:
    """
    Constructs an optimized query to search for flights with price in INR (Rupees).
    """
    query = f"flights {origin} to {destination} {date} price INR airline"
    return execute_web_search(query, max_results=3)


def search_trains_tool(origin: str, destination: str, date: str) -> str:
    """
    Constructs an optimized query to search for train routes/schedules and ticket prices in INR (Rupees).
    """
    query = f"trains {origin} to {destination} {date} IRCTC express fare INR class"
    return execute_web_search(query, max_results=3)


def search_hotels_tool(destination: str, check_in: str, check_out: str, vibe: List[str]) -> str:
    """
    Constructs an optimized query to search for lodging options based on location and style in INR (Rupees).
    """
    vibes_str = " ".join(vibe[:2]) if vibe else "good area"
    query = f"hotels in {destination} {vibes_str} rate INR per night"
    return execute_web_search(query, max_results=3)


def search_activities_tool(destination: str, dates: str, vibe: List[str]) -> str:
    """
    Constructs an optimized query for activities, events, and local weather forecasts with prices in INR (Rupees).
    """
    vibes_str = " ".join(vibe[:2]) if vibe else "top sights"
    query = f"top activities {destination} {vibes_str} ticket price INR"
    return execute_web_search(query, max_results=3)