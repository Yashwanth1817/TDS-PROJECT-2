# app/solver/submitter.py
from typing import Any, Dict
import httpx

from .parser import QuizInfo


async def submit_answer(
    quiz_info: QuizInfo,
    answer: Any,
    email: str,
    secret: str,
    quiz_url: str,
) -> Dict[str, Any]:
    """
    Submit the answer to the quiz's submit URL.

    If the page provided a payload_template, we start from that and
    overwrite the relevant fields (email, secret, url, answer_key).
    Otherwise we fall back to a simple default payload.

    We DO NOT crash on non-2xx responses; we just log and return {}.
    """

    # Build payload
    if quiz_info.payload_template:
        payload = dict(quiz_info.payload_template)  # copy

        for key in payload.keys():
            lk = key.lower()
            if lk == "email":
                payload[key] = email
            elif lk == "secret":
                payload[key] = secret
            elif lk == "url":
                payload[key] = quiz_url

        payload[quiz_info.answer_key] = answer
    else:
        payload = {
            "email": email,
            "secret": secret,
            "url": quiz_url,
            quiz_info.answer_key: answer,
        }

    # Send
    async with httpx.AsyncClient(timeout=60) as client:
        try:
            resp = await client.post(quiz_info.submit_url, json=payload)
            # Do NOT raise_for_status; just try to parse JSON
            try:
                return resp.json()
            except ValueError:
                print(f"[submitter] Non-JSON response from {quiz_info.submit_url}: {resp.text[:200]}")
                return {}
        except httpx.HTTPError as e:
            print(f"[submitter] HTTP error submitting to {quiz_info.submit_url}: {e}")
            return {}
