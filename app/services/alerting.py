from datetime import datetime, timezone
import requests
from flask import current_app
from app.extensions import db
from app.models import AlertState

STATE_KEY = "temperature_critical"


def _now():
    return datetime.now(timezone.utc)


def _get_state():
    state = AlertState.query.get(STATE_KEY)
    if not state:
        state = AlertState(key=STATE_KEY, in_alert=False)
        db.session.add(state)
        db.session.flush()
    return state


def _send_discord(title, description, color):
    webhook_url = current_app.config["DISCORD_WEBHOOK_URL"]
    if not webhook_url:
        current_app.logger.warning("DISCORD_WEBHOOK_URL belum diatur; alert dilewati: %s", title)
        return False

    payload = {
        "embeds": [
            {
                "title": title,
                "description": description,
                "color": color,
                "timestamp": _now().isoformat(),
            }
        ]
    }
    response = requests.post(webhook_url, json=payload, timeout=8)
    if response.status_code == 429:
        current_app.logger.warning("Discord rate-limit; alert tidak diulang paksa")
        return False
    response.raise_for_status()
    return True


def evaluate_temperature_alert(reading):
    threshold = current_app.config["CRITICAL_TEMP_C"]
    escalation_seconds = current_app.config["ALERT_ESCALATION_SECONDS"]
    state = _get_state()
    now = _now()
    sent = None

    if reading.temperature >= threshold:
        should_send_first = not state.in_alert
        should_escalate = (
            state.in_alert
            and state.last_alert_at
            and (now - state.last_alert_at).total_seconds() >= escalation_seconds
        )

        if should_send_first or should_escalate:
            title = "🔥 Suhu Kritis Terdeteksi" if should_send_first else "⚠️ Eskalasi Suhu Masih Kritis"
            description = (
                f"Suhu indoor {reading.temperature:.1f}°C melewati ambang {threshold:.1f}°C. "
                f"Kelembapan {reading.humidity:.1f}%. Waktu sensor: {reading.recorded_at.isoformat()}"
            )
            if _send_discord(title, description, 0xE74C3C):
                state.last_alert_at = now
                sent = "critical" if should_send_first else "escalation"
        state.in_alert = True
    elif state.in_alert:
        description = (
            f"Suhu kembali normal di {reading.temperature:.1f}°C (ambang {threshold:.1f}°C). "
            f"Kelembapan {reading.humidity:.1f}%."
        )
        if _send_discord("✅ Suhu Kembali Normal", description, 0x2ECC71):
            state.last_resolution_at = now
            sent = "resolved"
        state.in_alert = False

    state.updated_at = now
    db.session.commit()
    return {"in_alert": state.in_alert, "sent": sent, "threshold": threshold}
