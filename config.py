"""
Centralized LLM configuration for the Trip Concierge.

Supports dynamic provider switching (Groq / Gemini / Ollama) and lazy
instantiation so API keys updated at runtime (e.g., in Streamlit UI) are
immediately respected without requiring a server restart.

Provider priority (reads LLM_PROVIDER from .env, defaults to "groq"):
  1. "groq"   → ChatGroq (default: llama-3.1-8b-instant for high TPM & zero rate-limits)
  2. "gemini" → ChatGoogleGenerativeAI (default: gemini-2.0-flash)
  3. "ollama" → ChatOllama (local, slow but private)
"""

import os
from dotenv import load_dotenv

load_dotenv()


def get_llm():
    """Dynamically construct primary LLM based on active environment variables."""
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    model_name = os.getenv("LLM_MODEL", "").strip()

    if provider == "groq":
        from langchain_groq import ChatGroq
        target_model = model_name or "llama-3.1-8b-instant"
        api_key = os.getenv("GROQ_API_KEY")
        return ChatGroq(
            model=target_model,
            groq_api_key=api_key,
            temperature=0.2,
            max_retries=2
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return ChatOllama(model=model_name or "gemma4:e2b", base_url=base_url, format="json")

    # Default: Google Gemini (ultra-fast, generous free tier limits)
    from langchain_google_genai import ChatGoogleGenerativeAI
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    target_model = model_name or "gemini-3.1-flash-lite"
    return ChatGoogleGenerativeAI(
        model=target_model,
        google_api_key=api_key,
        temperature=0.2
    )


def get_eval_llm():
    """Dynamically construct evaluator LLM based on active environment variables."""
    return get_llm()


# Backwards-compatible aliases that resolve directly to real Runnable LLM instances
def _llm_getter():
    return get_llm()

class _CallableLLMWrapper:
    def __getattr__(self, name):
        return getattr(get_llm(), name)
    def invoke(self, *args, **kwargs):
        return get_llm().invoke(*args, **kwargs)
    def with_structured_output(self, *args, **kwargs):
        return get_llm().with_structured_output(*args, **kwargs)
    def __or__(self, other):
        return get_llm().__or__(other)
    def __ror__(self, other):
        return get_llm().__ror__(other)

llm = _CallableLLMWrapper()
eval_llm = _CallableLLMWrapper()
