"""
Centralized LLM configuration for the Trip Concierge.

All modules should import their LLM instances from here rather than
defining them locally.  This avoids duplicated init code and makes it
easy to swap providers (Groq / Gemini / Ollama) in one place.

Provider priority (reads LLM_PROVIDER from .env, defaults to "groq"):
  1. "groq"   → ChatGroq  (fast, cloud-hosted, default)
  2. "gemini" → ChatGoogleGenerativeAI
  3. "ollama" → ChatOllama (local, slow but private)
"""

import os
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "")


def _build_llm():
    """Construct the primary LLM used by sub-agents and evaluator."""

    if LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        model_name = LLM_MODEL or "gemini-2.0-flash"
        return ChatGoogleGenerativeAI(model=model_name)

    if LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        model_name = LLM_MODEL or "gemma4:e2b"
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return ChatOllama(model=model_name, base_url=base_url, format="json")

    # Default: Groq
    from langchain_groq import ChatGroq
    model_name = LLM_MODEL or "openai/gpt-oss-120b"
    return ChatGroq(model=model_name)


# Shared instances — import these in agents.py & evaluator.py
llm = _build_llm()
eval_llm = _build_llm()
