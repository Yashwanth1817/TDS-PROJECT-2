# app/solver/runner.py
from typing import Optional
from pydantic import HttpUrl

from ..config import settings
from . import browser, parser, agent, submitter

async def run_quiz_flow(email: str, secret: str, start_url: HttpUrl) -> None:
    """
    Main loop that:
    - visits quiz URL
    - parses question
    - calls agent to get answer
    - submits answer
    - follows next URL if provided
    """

    current_url: Optional[HttpUrl] = start_url

    while current_url:
        # 1. Load quiz page
        html = await browser.fetch_rendered_html(str(current_url))

        # 2. Parse page
        quiz_info = parser.parse_quiz_page(html, str(current_url))

        # 3. Get answer (dummy for now)
        answer = await agent.solve_quiz(quiz_info, email=email, secret=secret)

        # 4. Submit answer
        submit_result = await submitter.submit_answer(
            quiz_info=quiz_info,
            answer=answer,
            email=email,
            secret=secret,
            quiz_url=str(current_url),
        )

        # 5. Check if there is next URL
        next_url = submit_result.get("url")
        if not next_url:
            break

        current_url = next_url
