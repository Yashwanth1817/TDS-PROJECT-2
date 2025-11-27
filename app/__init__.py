# app/llm.py
from typing import Optional, Dict, Any
from openai import OpenAI

from .config import settings

_client: Optional[OpenAI] = None

def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def llm_extract_plan(question_text: str) -> Dict[str, Any]:
    """
    Use LLM to extract a simple 'plan' from the quiz question:
    - operation: sum / mean / max / min
    - column: name of column, if any
    We keep this VERY small, just to show real LLM usage.
    """
    client = get_client()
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
                {"role": "system", "content": "You extract structured plans for data analysis tasks."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        content = completion.choices[0].message.content
        import json
        plan = json.loads(content)
        return {
            "operation": plan.get("operation", "none"),
            "column": plan.get("column"),
        }
    except Exception as e:
        print(f"[llm] Error calling LLM: {e}")
        return {"operation": "none", "column": None}
