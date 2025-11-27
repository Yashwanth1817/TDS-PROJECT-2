# app/config.py

from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv
import os

# Load values from .env file into environment variables
load_dotenv()

class Settings(BaseModel):
    tds_email: EmailStr
    tds_secret: str
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"

def get_settings() -> Settings:
    return Settings(
        tds_email=os.environ.get("TDS_EMAIL", "test@example.com"),
        tds_secret=os.environ.get("TDS_SECRET", ""),
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        openai_model=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
    )

settings = get_settings()
