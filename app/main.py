# app/main.py

import sys
import asyncio

# IMPORTANT for Windows: ensure event loop supports subprocesses (needed for Playwright)
if sys.platform.startswith("win"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except AttributeError:
        # In case this policy is missing in some Python versions
        pass

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from .config import settings
from .models import QuizRequest, QuizAcceptedResponse
from .solver.runner import run_quiz_flow

app = FastAPI(
    title="TDS Project 2 - Quiz Solver",
    description="IITM TDS Project 2 API endpoint that solves quiz tasks.",
    version="0.1.0",
)

# Optional but nice: a simple root endpoint so / shows something
@app.get("/")
async def root():
    return {
        "message": "TDS Project 2 API is running.",
        "endpoints": ["/quiz", "/docs", "/redoc"]
    }

# Return 400 for invalid JSON
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid JSON payload", "errors": exc.errors()},
    )

@app.post("/quiz", response_model=QuizAcceptedResponse)
async def quiz_endpoint(payload: QuizRequest, background_tasks: BackgroundTasks):
    # 403 for invalid secret
    if payload.secret != settings.tds_secret:
        raise HTTPException(status_code=403, detail="Invalid secret")

    # Use configured email for submissions
    email_for_quiz = settings.tds_email

    # Start background quiz solver
    background_tasks.add_task(
        run_quiz_flow,
        email_for_quiz,
        settings.tds_secret,
        payload.url,
    )

    return QuizAcceptedResponse(
        ok=True,
        message="Quiz accepted. Solver started.",
        details={
            "start_url": str(payload.url),
            "email_used": email_for_quiz,
        },
    )
