from datetime import datetime, timedelta, timezone
import requests
from flask import current_app

_cache = {"payload": None, "expires_at": None}


def get_outdoor_weather(force=False):
    now = datetime.now(timezone.utc)
    if not force and _cache["payload"] and _cache["expires_at"] and _cache["expires_at"] > now:
        return _cache["payload"]

    api_key = current_app.config["OPENWEATHER_API_KEY"]
    if not api_key:
        return {"temperature": None, "humidity": None, "city": "Semarang", "error": "OPENWEATHER_API_KEY belum diatur"}

    response = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={"q": current_app.config["OPENWEATHER_CITY"], "appid": api_key, "units": "metric", "lang": "id"},
        timeout=8,
    )
    response.raise_for_status()
    data = response.json()
    payload = {
        "temperature": data["main"]["temp"],
        "humidity": data["main"].get("humidity"),
        "city": data.get("name", "Semarang"),
        "description": data.get("weather", [{}])[0].get("description", ""),
        "recorded_at": datetime.fromtimestamp(data.get("dt", now.timestamp()), tz=timezone.utc).isoformat(),
    }
    _cache["payload"] = payload
    _cache["expires_at"] = now + timedelta(minutes=5)
    return payload
