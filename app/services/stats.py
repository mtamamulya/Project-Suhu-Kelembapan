from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from app.extensions import db
from app.models import SensorReading

RANGE_MAP = {
    "live": timedelta(minutes=10),
    "1h": timedelta(hours=1),
    "3h": timedelta(hours=3),
    "12h": timedelta(hours=12),
    "24h": timedelta(hours=24),
}


def utc_now():
    return datetime.now(timezone.utc)


def parse_timestamp(value):
    if not value:
        return utc_now()
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    cleaned = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(cleaned)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def window_start(range_key):
    return utc_now() - RANGE_MAP.get(range_key, RANGE_MAP["live"])


def readings_for_range(range_key):
    return (
        SensorReading.query.filter(SensorReading.recorded_at >= window_start(range_key))
        .order_by(SensorReading.recorded_at.asc())
        .all()
    )


def latest_reading():
    return SensorReading.query.order_by(SensorReading.recorded_at.desc()).first()


def summarize(readings):
    if not readings:
        return {
            "temperature": {"min": None, "max": None, "avg": None},
            "humidity": {"min": None, "max": None, "avg": None},
            "total": 0,
        }
    temps = [row.temperature for row in readings]
    hums = [row.humidity for row in readings]
    return {
        "temperature": {"min": min(temps), "max": max(temps), "avg": sum(temps) / len(temps)},
        "humidity": {"min": min(hums), "max": max(hums), "avg": sum(hums) / len(hums)},
        "total": len(readings),
    }


def today_stats():
    now = utc_now()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    result = (
        db.session.query(
            func.min(SensorReading.temperature),
            func.max(SensorReading.temperature),
            func.avg(SensorReading.temperature),
            func.min(SensorReading.humidity),
            func.max(SensorReading.humidity),
            func.avg(SensorReading.humidity),
            func.count(SensorReading.id),
        )
        .filter(SensorReading.recorded_at >= start)
        .one()
    )
    return {
        "temperature": {"min": result[0], "max": result[1], "avg": result[2]},
        "humidity": {"min": result[3], "max": result[4], "avg": result[5]},
        "total": result[6],
        "date_utc": start.date().isoformat(),
    }
