# app/models.py
from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, Any, Dict

class QuizRequest(BaseModel):
    email: EmailStr
    secret: str
    url: HttpUrl

    class Config:
        extra = "allow"  # allow extra fields from IITM if any

class QuizAcceptedResponse(BaseModel):
    ok: bool = True
    message: str = "Quiz accepted. Solver running in background."
    details: Optional[Dict[str, Any]] = None
