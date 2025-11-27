# app.py  (ROOT file for Hugging Face Space)

from app.main import app as fastapi_app

# Hugging Face expects a global variable named "app"
app = fastapi_app
