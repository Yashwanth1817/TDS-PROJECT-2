# app/solver/parser.py
from dataclasses import dataclass
from bs4 import BeautifulSoup
import re
import json
from typing import Optional, Dict, Any

@dataclass
class QuizInfo:
    quiz_url: str
    question_text: str
    submit_url: str
    payload_template: Optional[Dict[str, Any]] = None
    answer_key: str = "answer"
    answer_type: Optional[str] = None


def parse_quiz_page(html: str, quiz_url: str) -> QuizInfo:
    soup = BeautifulSoup(html, "html.parser")

    # Extract visible text as question context
    question_text = soup.get_text(separator="\n", strip=True)[:4000]

    submit_url = quiz_url  # default fallback

    # Look for submit URL inside visible text
    match = re.search(r'https?://\S+/submit', question_text)
    if match:
        submit_url = match.group(0)

    # Look for JSON payload inside <pre> blocks
    payload_template = None
    pre_blocks = soup.find_all("pre")

    for pre in pre_blocks:
        text = pre.get_text()
        try:
            # Remove // comments
            cleaned = re.sub(r'//.*', '', text)
            payload_template = json.loads(cleaned)

            # Try detecting answer key inside this payload
            for key in payload_template.keys():
                if key.lower() in ["answer", "result", "value"]:
                    answer_key = key
                    break
            else:
                answer_key = "answer"

            # Detect type of the answer expected
            value = payload_template.get(answer_key)
            if isinstance(value, int) or isinstance(value, float):
                answer_type = "number"
            elif isinstance(value, str):
                answer_type = "string"
            elif isinstance(value, dict):
                answer_type = "json"
            else:
                answer_type = None

            return QuizInfo(
                quiz_url=quiz_url,
                question_text=question_text,
                submit_url=submit_url,
                payload_template=payload_template,
                answer_key=answer_key,
                answer_type=answer_type,
            )

        except json.JSONDecodeError:
            continue

    # Default return
    return QuizInfo(
        quiz_url=quiz_url,
        question_text=question_text,
        submit_url=submit_url,
        payload_template=None,
        answer_key="answer",
        answer_type=None,
    )
