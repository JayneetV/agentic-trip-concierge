import time
from typing import List, Type, TypeVar
from pydantic import BaseModel, ValidationError
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models import BaseChatModel
import json
import re

T = TypeVar("T", bound=BaseModel)

def _try_parse_json_fallback(raw_text: str, target_schema: Type[T]) -> List[T]:
    """
    Attempt to extract structured data from raw LLM text output when
    with_structured_output fails. Handles both single objects and arrays.
    """
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_text)
    text_to_parse = json_match.group(1).strip() if json_match else raw_text.strip()
    
    try:
        data = json.loads(text_to_parse)
    except json.JSONDecodeError:
        for pattern in [r'\[[\s\S]*\]', r'\{[\s\S]*\}']:
            match = re.search(pattern, text_to_parse)
            if match:
                try:
                    data = json.loads(match.group())
                    break
                except json.JSONDecodeError:
                    continue
        else:
            return []
    
    results = []
    items = data if isinstance(data, list) else data.get("items", [data])
    
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            results.append(target_schema(**item))
        except (ValidationError, TypeError):
            continue
    
    return results


def parse_search_results_with_llm(
    llm: BaseChatModel,
    target_schema: Type[T],
    raw_search_text: str,
    context_prompt: str
) -> List[T]:
    """
    Uses an LLM to parse raw web search text into a list of structured Pydantic objects.
    Includes rate-limit (429) backoff and smart fallback estimation.
    """
    class ContainerSchema(BaseModel):
        items: List[target_schema]  # type: ignore

    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a precise travel data extraction specialist. "
            "Extract 1 to 3 realistic options from the search text matching the user request. "
            "Context: {context}"
        )),
        ("user", "Search text:\n{raw_text}")
    ])

    structured_llm = llm.with_structured_output(ContainerSchema)
    chain = prompt | structured_llm

    for attempt in range(2):
        try:
            result = chain.invoke({
                "context": context_prompt,
                "raw_text": raw_search_text
            })
            if result and getattr(result, "items", None):
                return result.items
            break
        except Exception as e:
            err_str = str(e).lower()
            if "429" in err_str or "rate" in err_str or "limit" in err_str or "resourceexhausted" in err_str:
                print(f"[!] Rate limit detected for {target_schema.__name__}. Backing off for 1.5s (attempt {attempt+1}/2)...")
                time.sleep(1.5)
            else:
                print(f"Extraction error for schema {target_schema.__name__}: {e}")
                break

    # Fallback: try invoking without structured output and parsing manually
    try:
        plain_chain = prompt | llm
        raw_result = plain_chain.invoke({
            "context": context_prompt,
            "raw_text": raw_search_text
        })
        raw_content = raw_result.content if hasattr(raw_result, 'content') else str(raw_result)
        fallback_items = _try_parse_json_fallback(raw_content, target_schema)
        if fallback_items:
            return fallback_items
    except Exception as fallback_err:
        print(f"  ↳ Fallback parsing also failed: {fallback_err}")
    
    return []
