# app/llm.py
from typing import Optional, Dict, Any
import json

from openai import OpenAI

from .config import settings

_client: Optional[OpenAI] = None


def get_client() -> Optional[OpenAI]:
    """
    Return a cached OpenAI client, or None if API key is missing.
    """
    global _client

    if not settings.openai_api_key:
        print("[llm] OPENAI_API_KEY not set; skipping LLM calls.")
        return None

    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)

    return _client


def llm_extract_plan(question_text: str) -> Dict[str, Any]:
    """
    Use LLM to extract a simple 'plan' from the quiz question:
    - operation: sum / mean / max / min / none
    - column: name of column, if any

    Returns:
      {"operation": "...", "column": "... or None"}
    """
    client = get_client()
    if client is None:
        # LLM not available; caller will fall back to regex heuristics
        return {"operation": "none", "column": None}

    # Default safe result
    default = {"operation": "none", "column": None}

    prompt = f"""
You are helping to solve data quiz questions.

Given the question text below, output a JSON object with:
- "operation": one of ["sum","mean","max","min","none"]
- "column": the exact column name if mentioned (without quotes), else null.

Question:
{question_text}
"""

    try:
        completion = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": "You extract structured plans for data analysis tasks and reply with ONLY valid JSON."
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        content = completion.choices[0].message.content
        plan = json.loads(content)

        return {
            "operation": plan.get("operation", "none"),
            "column": plan.get("column"),
        }
    except Exception as e:
        print(f"[llm] Error calling LLM or parsing JSON: {e}")
        return default
