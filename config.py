"""
Centralized LLM configuration for the Trip Concierge.

Supports dynamic provider switching (Groq / Gemini / Ollama) and session-scoped
API credentials so keys entered by a user in the web UI remain strictly isolated
to their active browser session and are never shared or leaked across devices.
"""

import os
from typing import Optional, Dict
from dotenv import load_dotenv

load_dotenv()


def get_llm(api_keys: Optional[Dict[str, str]] = None):
    """
    Constructs an LLM instance dynamically.
    Prioritizes request-scoped session credentials over global environment variables.
    """
    api_keys = api_keys or {}
    provider = (api_keys.get("provider") or os.getenv("LLM_PROVIDER", "gemini")).lower()
    model_name = (api_keys.get("model") or os.getenv("LLM_MODEL", "")).strip()

    if provider == "groq":
        from langchain_groq import ChatGroq
        target_model = model_name or "llama-3.1-8b-instant"
        key = api_keys.get("groq_key") or os.getenv("GROQ_API_KEY")
        return ChatGroq(
            model=target_model,
            groq_api_key=key,
            temperature=0.2,
            max_retries=2
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return ChatOllama(model=model_name or "gemma4:e2b", base_url=base_url, format="json")

    # Default: Google Gemini
    from langchain_google_genai import ChatGoogleGenerativeAI
    key = api_keys.get("gemini_key") or api_keys.get("google_key") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    target_model = model_name or "gemini-3.1-flash-lite"
    return ChatGoogleGenerativeAI(
        model=target_model,
        google_api_key=key,
        temperature=0.2
    )


def get_eval_llm(api_keys: Optional[Dict[str, str]] = None):
    """Constructs evaluator LLM dynamically with session-scoped credentials."""
    return get_llm(api_keys=api_keys)


# Backwards-compatible aliases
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
