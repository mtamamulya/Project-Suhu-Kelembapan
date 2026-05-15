import requests
from flask import current_app
from app.models import SensorReading
from app.services.stats import today_stats
from app.services.weather import get_outdoor_weather


def _fmt(value, suffix=""):
    if value is None:
        return "tidak tersedia"
    if isinstance(value, float):
        return f"{value:.2f}{suffix}"
    return f"{value}{suffix}"


def build_sensor_context():
    latest_rows = SensorReading.query.order_by(SensorReading.recorded_at.desc()).limit(50).all()
    latest_rows = list(reversed(latest_rows))
    stats = today_stats()
    outdoor = get_outdoor_weather()
    history_lines = [
        f"{row.recorded_at.isoformat()} | suhu={row.temperature:.2f}C | kelembapan={row.humidity:.2f}%"
        for row in latest_rows
    ]
    return "\n".join(
        [
            "Anda adalah asisten analitik IoT untuk dashboard suhu dan kelembapan indoor.",
            "Jawab ringkas, berbasis data, dalam Bahasa Indonesia. Jika data kurang, jelaskan keterbatasannya.",
            "Analisis anomali, tren, risiko perangkat/ruangan, dan bandingkan indoor dengan outdoor Semarang.",
            f"Statistik hari ini UTC: total={stats['total']}, "
            f"suhu_min={_fmt(stats['temperature']['min'], 'C')}, suhu_max={_fmt(stats['temperature']['max'], 'C')}, "
            f"suhu_avg={_fmt(stats['temperature']['avg'], 'C')}, hum_min={_fmt(stats['humidity']['min'], '%')}, "
            f"hum_max={_fmt(stats['humidity']['max'], '%')}, hum_avg={_fmt(stats['humidity']['avg'], '%')}.",
            f"Outdoor Semarang: suhu={_fmt(outdoor.get('temperature'), 'C')}, kelembapan={_fmt(outdoor.get('humidity'), '%')}, "
            f"kondisi={outdoor.get('description', 'tidak tersedia')}.",
            "50 data historis terakhir:",
            "\n".join(history_lines) if history_lines else "Belum ada data sensor.",
        ]
    )


def ask_gemini(user_message):
    api_key = current_app.config["GEMINI_API_KEY"]
    if not api_key:
        return {"reply": "GEMINI_API_KEY belum diatur di .env.", "error": "missing_api_key"}

    model = current_app.config["GEMINI_MODEL"]
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "system_instruction": {"parts": [{"text": build_sensor_context()}]},
        "contents": [{"role": "user", "parts": [{"text": user_message}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 700},
    }
    response = requests.post(endpoint, params={"key": api_key}, json=body, timeout=20)
    response.raise_for_status()
    data = response.json()
    candidates = data.get("candidates", [])
    if not candidates:
        return {"reply": "Gemini tidak mengembalikan jawaban.", "raw": data}
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts).strip()
    return {"reply": text or "Respons kosong dari Gemini."}
