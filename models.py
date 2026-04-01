from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize database
db = SQLAlchemy()


# 4. Devices Table
class Device(db.Model):
    __tablename__ = 'devices'
    
    device_id = db.Column(db.String(50), primary_key=True)
    device_name = db.Column(db.String(100), nullable=False)
    location_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.Text, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    install_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    last_seen = db.Column(db.DateTime, nullable=True)

    # Relationships
    sensor_readings = db.relationship('SensorReading', backref='device', lazy=True)
    incidents = db.relationship('Incident', backref='device', lazy=True)


# 6. Incidents Table
class Incident(db.Model):
    __tablename__ = 'incidents'
    
    incident_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(50), db.ForeignKey('devices.device_id'), nullable=False)
    start_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    peak_gas_value = db.Column(db.Integer, nullable=False)
    duration = db.Column(db.Integer, nullable=False) # Duration in seconds
    ventilation_status = db.Column(db.String(50), nullable=False)
    clearance_estimate = db.Column(db.Integer, nullable=False) # Estimated safe time
    report_path = db.Column(db.Text, nullable=True)
    report_hash = db.Column(db.String(128), nullable=True) # SHA256 hash
    
    # Relationships
    sensor_readings = db.relationship('SensorReading', backref='incident', lazy=True)
    alerts = db.relationship('Alert', backref='incident', lazy=True)


# 5. Sensor Readings Table
class SensorReading(db.Model):
    __tablename__ = 'sensor_readings'
    
    reading_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(50), db.ForeignKey('devices.device_id'), nullable=False)
    gas_value = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    incident_id = db.Column(db.Integer, db.ForeignKey('incidents.incident_id'), nullable=True)


# 7. Alerts Table
class Alert(db.Model):
    __tablename__ = 'alerts'
    
    alert_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    incident_id = db.Column(db.Integer, db.ForeignKey('incidents.incident_id'), nullable=False)
    recipient = db.Column(db.String(100), nullable=False)
    method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), nullable=False)
    sent_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


# 8. Telegram Contacts Table
class TelegramContact(db.Model):
    __tablename__ = 'telegram_contacts'
    
    contact_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    contact_name = db.Column(db.String(100), nullable=False)
    telegram_id = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(50), nullable=False)


# 9. Phone Contacts Table
class PhoneContact(db.Model):
    __tablename__ = 'phone_contacts'
    
    contact_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False) # Include country code e.g., +91...
    role = db.Column(db.String(50), nullable=False)


# Database initialization is now handled in app.py
