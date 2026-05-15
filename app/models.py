from datetime import datetime, timezone
from .extensions import db


class SensorReading(db.Model):
    __tablename__ = "sensor_readings"

    id = db.Column(db.Integer, primary_key=True)
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "temperature": self.temperature,
            "humidity": self.humidity,
            "recorded_at": self.recorded_at.isoformat(),
            "created_at": self.created_at.isoformat(),
        }


class AlertState(db.Model):
    __tablename__ = "alert_states"

    key = db.Column(db.String(64), primary_key=True)
    in_alert = db.Column(db.Boolean, nullable=False, default=False)
    last_alert_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_resolution_at = db.Column(db.DateTime(timezone=True), nullable=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
