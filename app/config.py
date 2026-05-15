import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///sensor.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CRITICAL_TEMP_C = float(os.getenv("CRITICAL_TEMP_C", "32"))
    DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")
    ALERT_ESCALATION_SECONDS = int(os.getenv("ALERT_ESCALATION_SECONDS", "300"))

    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
    OPENWEATHER_CITY = os.getenv("OPENWEATHER_CITY", "Semarang,id")

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
