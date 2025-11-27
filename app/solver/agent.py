# app/solver/agent.py

from typing import Any, Optional
import re
import io

import httpx
import pandas as pd

from app.llm import llm_extract_plan
from .parser import QuizInfo


def _find_file_url(text: str) -> Optional[str]:
    """
    Find the first file URL (csv/xlsx/xls/tsv) mentioned in the question text.
    """
    pattern = r"https?://\S+\.(?:csv|xlsx?|tsv)"
    match = re.search(pattern, text)
    if match:
        return match.group(0)
    return None


def _guess_column_name(text: str) -> Optional[str]:
    """
    Try to guess the column name from the question.
    Often written like: "value" column.
    """
    match = re.search(r'"([^"]+)"\s+column', text, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def _guess_operation(text: str) -> str:
    """
    Guess the operation: 'sum', 'mean', 'max', 'min', etc.
    """
    t = text.lower()
    if "sum of" in t or "total of" in t:
        return "sum"
    if "average of" in t or "mean of" in t or "avg of" in t:
        return "mean"
    if "maximum" in t or "largest" in t or "max of" in t:
        return "max"
    if "minimum" in t or "smallest" in t or "min of" in t:
        return "min"
    return "sum"  # default


async def _download_file(url: str) -> Optional[bytes]:
    """
    Download a file from the given URL.
    Returns bytes, or None if there is an HTTP/network error.
    """
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.content
    except httpx.HTTPError as e:
        print(f"[agent] Error downloading file {url}: {e}")
        return None


async def solve_quiz(quiz_info: QuizInfo, email: str, secret: str) -> Any:
    """
    First real solver version.

    Handles questions like:
    - "Download file. What is the sum/average/... of the \"value\" column?"

    Strategy:
      - Find CSV/Excel URL in question_text
      - Download file
      - Load with pandas
      - Use LLM to suggest column & operation (fallback to regex)
      - Return numeric result
    """

    # If answer is not numeric, still dummy for now
    if quiz_info.answer_type not in (None, "number"):
        return "dummy-answer"

    question = quiz_info.question_text

    # 1. Find file URL in question text
    file_url = _find_file_url(question)
    if not file_url:
        print("[agent] No data file URL detected in question. Falling back to 42.")
        return 42

    print(f"[agent] Detected data file URL: {file_url}")

    # 2. Download the file
    content = await _download_file(file_url)
    if content is None:
        print("[agent] Failed to download data file, falling back to 42.")
        return 42

    # 3. Load into pandas
    file_url_lower = file_url.lower()
    try:
        if file_url_lower.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        elif file_url_lower.endswith(".tsv"):
            df = pd.read_csv(io.BytesIO(content), sep="\t")
        elif file_url_lower.endswith(".xlsx") or file_url_lower.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(content))
        else:
            print("[agent] Unsupported file type, falling back to 42.")
            return 42
    except Exception as e:
        print(f"[agent] Error reading data file with pandas: {e}")
        return 42

    print("[agent] DataFrame columns:", list(df.columns))

    # 4. Ask LLM for plan (operation + column), with regex fallback
    plan = llm_extract_plan(question)
    col = plan.get("column") if plan.get("column") else _guess_column_name(question)
    op = plan.get("operation") if plan.get("operation") and plan["operation"] != "none" else _guess_operation(question)

    if col is None:
        # If we couldn't detect a column name, just take the first numeric column
        numeric_cols = df.select_dtypes(include=["number"]).columns
        if not len(numeric_cols):
            print("[agent] No numeric columns found, falling back to 42.")
            return 42
        col = numeric_cols[0]
        print(f"[agent] Using first numeric column: {col}")
    else:
        print(f"[agent] Using column: {col}")

    if col not in df.columns:
        print(f"[agent] Column '{col}' not found in DataFrame, falling back to 42.")
        return 42

    series = df[col]

    # 5. Apply operation
    if op == "sum":
        result = float(series.sum())
    elif op == "mean":
        result = float(series.mean())
        print(f"[agent] Operation set to default 'sum'")
    elif op == "max":
        result = float(series.max())
    elif op == "min":
        result = float(series.min())
    else:
        # Fallback
        result = float(series.sum())

    print(f"[agent] Operation: {op}, Result: {result}")

    # Avoid 1234.0 when it's really an int
    if result.is_integer():
        return int(result)
    return result
