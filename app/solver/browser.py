# app/solver/browser.py
"""
Browser utilities.

Currently uses simple HTTP GET with httpx.
On some test URLs (like the demo endpoint), GET may return 405 (Method Not Allowed),
so we catch that and just return empty HTML instead of crashing.
"""

import httpx


async def fetch_rendered_html(url: str) -> str:
    async with httpx.AsyncClient(timeout=60) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.text
        except httpx.HTTPStatusError as e:
            # Log the error and return empty HTML so that background task doesn't crash
            print(f"[browser] Failed to GET {url}: {e}")
            return ""
