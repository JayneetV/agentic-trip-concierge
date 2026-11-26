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


"""
Centralized LLM configuration for the Trip Concierge.

Supports dynamic provider switching (Groq / Gemini / Ollama) and lazy
instantiation so API keys updated at runtime (e.g., in Streamlit UI) are
immediately respected without requiring a server restart.

Provider priority (reads LLM_PROVIDER from .env, defaults to "groq"):
  1. "groq"   → ChatGroq  (fast, cloud-hosted, default)
  2. "gemini" → ChatGoogleGenerativeAI
  3. "ollama" → ChatOllama (local, slow but private)
"""

import os
from dotenv import load_dotenv

load_dotenv()


def get_llm():
    """Dynamically construct primary LLM based on active environment variables."""
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    model_name = os.getenv("LLM_MODEL", "")

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=model_name or "gemini-2.0-flash")

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        return ChatOllama(model=model_name or "gemma4:e2b", base_url=base_url, format="json")

    # Default: Groq
    from langchain_groq import ChatGroq
    return ChatGroq(model=model_name or "openai/gpt-oss-120b")


def get_eval_llm():
    """Dynamically construct evaluator LLM based on active environment variables."""
    return get_llm()


class _DynamicLLMProxy:
    """Proxy object that resolves to the current LLM at call-time."""
    def __getattr__(self, name):
        return getattr(get_llm(), name)

    def with_structured_output(self, *args, **kwargs):
        return get_llm().with_structured_output(*args, **kwargs)

    def invoke(self, *args, **kwargs):
        return get_llm().invoke(*args, **kwargs)

    def __or__(self, other):
        return get_llm().__or__(other)

    def __ror__(self, other):
        return get_llm().__ror__(other)


# Backwards-compatible shared instances that resolve dynamically
llm = _DynamicLLMProxy()
eval_llm = _DynamicLLMProxy()

