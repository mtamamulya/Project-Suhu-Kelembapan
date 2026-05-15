from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import SensorReading
from app.services.alerting import evaluate_temperature_alert
from app.services.ai import ask_gemini
from app.services.stats import latest_reading, parse_timestamp, readings_for_range, summarize
from app.services.weather import get_outdoor_weather

api_bp = Blueprint("api", __name__)


def _validate_float(payload, key, min_value=None, max_value=None):
    if key not in payload:
        raise ValueError(f"Field '{key}' wajib ada")
    value = float(payload[key])
    if min_value is not None and value < min_value:
        raise ValueError(f"Field '{key}' terlalu kecil")
    if max_value is not None and value > max_value:
        raise ValueError(f"Field '{key}' terlalu besar")
    return value


@api_bp.post("/ingest")
def ingest_reading():
    payload = request.get_json(silent=True) or {}
    try:
        reading = SensorReading(
            temperature=_validate_float(payload, "temperature", -40, 125),
            humidity=_validate_float(payload, "humidity", 0, 100),
            recorded_at=parse_timestamp(payload.get("timestamp") or payload.get("recorded_at")),
        )
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    db.session.add(reading)
    db.session.commit()
    alert = evaluate_temperature_alert(reading)
    return jsonify({"reading": reading.to_dict(), "alert": alert}), 201


@api_bp.get("/readings/latest")
def latest():
    reading = latest_reading()
    return jsonify({"reading": reading.to_dict() if reading else None})


@api_bp.get("/readings")
def readings():
    range_key = request.args.get("range", "live")
    rows = readings_for_range(range_key)
    return jsonify({
        "range": range_key,
        "readings": [row.to_dict() for row in rows],
        "stats": summarize(rows),
    })


@api_bp.get("/weather/outdoor")
def outdoor_weather():
    return jsonify(get_outdoor_weather())


@api_bp.post("/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    if not message:
        return jsonify({"error": "message wajib diisi"}), 400
    return jsonify(ask_gemini(message))
