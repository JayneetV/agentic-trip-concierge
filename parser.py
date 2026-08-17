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
    # Try to find JSON in the response (could be wrapped in markdown fences)
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_text)
    text_to_parse = json_match.group(1).strip() if json_match else raw_text.strip()
    
    try:
        data = json.loads(text_to_parse)
    except json.JSONDecodeError:
        # Try to find a JSON object or array anywhere in the text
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
    """
    # Create a wrapper schema for list extraction
    class ContainerSchema(BaseModel):
        items: List[target_schema]  # type: ignore

    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a precise data extraction specialist. Extrapolate structured data "
            "from raw unstructured web search snippets.\n"
            "Context/Task: {context}\n"
            "Return realistic estimates based on the text. If specific fields (like exact check-in times) "
            "are missing from snippets, provide standard reasonable defaults."
        )),
        ("user", "Raw Search Text:\n{raw_text}")
    ])

    structured_llm = llm.with_structured_output(ContainerSchema)
    chain = prompt | structured_llm

    try:
        result = chain.invoke({
            "context": context_prompt,
            "raw_text": raw_search_text
        })
        return result.items if result else []
    except Exception as e:
        print(f"Extraction error for schema {target_schema.__name__}: {e}")
        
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
                print(f"  ↳ Fallback parsing recovered {len(fallback_items)} {target_schema.__name__} items")
                return fallback_items
        except Exception as fallback_err:
            print(f"  ↳ Fallback parsing also failed: {fallback_err}")
        
        return []